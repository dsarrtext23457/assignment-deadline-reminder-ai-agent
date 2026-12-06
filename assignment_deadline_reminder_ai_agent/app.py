import streamlit as st
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from database import init_db, add_assignment, list_assignments, update_assignment, delete_assignment, get_setting, set_setting
from ai_assistant import generate_study_plan, prioritize_assignments, parse_assignment_text

st.set_page_config(page_title="Assignment Reminder AI", page_icon="📚", layout="wide")
init_db()

def get_tz():
    name = get_setting("timezone", "Asia/Karachi")
    try:
        return ZoneInfo(name)
    except Exception:
        return ZoneInfo("UTC")

tz = get_tz()
now = datetime.now(tz)

st.title("📚 Assignment Deadline Reminder AI Agent")
st.caption("Manage academic deadlines, create AI study plans, and receive Telegram reminders.")

with st.sidebar:
    st.header("⚙️ Settings")
    current_tz = get_setting("timezone", "Asia/Karachi")
    timezone_options = ["Asia/Karachi", "Europe/London", "Asia/Dubai", "UTC"]
    chosen_tz = st.selectbox("Your timezone", timezone_options,
                             index=timezone_options.index(current_tz) if current_tz in timezone_options else 0)
    if st.button("Save timezone"):
        set_setting("timezone", chosen_tz)
        st.success("Timezone saved. Refresh the page to apply it.")
    st.divider()
    st.subheader("Telegram connection")
    saved_chat = get_setting("telegram_chat_id", "")
    chat_id = st.text_input("Telegram Chat ID", value=saved_chat,
                            help="In Telegram, send /start to your bot, then /myid. Paste the ID here.")
    if st.button("Save Telegram Chat ID"):
        set_setting("telegram_chat_id", chat_id.strip())
        st.success("Telegram Chat ID saved.")
    st.caption("The bot must be running and you must have pressed Start before reminders can arrive.")

assignments = list_assignments()
pending = [a for a in assignments if a["status"] == "Pending"]
completed = [a for a in assignments if a["status"] == "Completed"]
overdue = [a for a in pending if datetime.fromisoformat(a["deadline"]) < now]

c1, c2, c3, c4 = st.columns(4)
c1.metric("Total assignments", len(assignments))
c2.metric("Pending", len(pending))
c3.metric("Completed", len(completed))
c4.metric("Overdue", len(overdue))

tab_add, tab_view, tab_ai, tab_help = st.tabs(["➕ Add assignment", "📋 My assignments", "🤖 AI study assistant", "ℹ️ How to use"])

with tab_add:
    st.subheader("Create a new assignment")
    mode = st.radio("How would you like to add it?", ["Manual entry", "AI-assisted entry"], horizontal=True)
    if mode == "AI-assisted entry":
        raw = st.text_area("Describe your assignment in everyday language",
                           placeholder="Example: Database lab report for DBMS, due 15 December at 11:59 PM, high priority.")
        if st.button("Extract assignment details with AI"):
            result = parse_assignment_text(raw)
            if result:
                st.session_state["ai_extracted"] = result
                st.success("Details extracted. Review and save them below.")
            else:
                st.info("AI extraction is unavailable or could not understand the text. Enter the details manually.")
    extracted = st.session_state.get("ai_extracted", {})
    with st.form("assignment_form"):
        title = st.text_input("Assignment title", value=extracted.get("title", ""))
        subject = st.text_input("Subject / course", value=extracted.get("subject", ""))
        description = st.text_area("Description", value=extracted.get("description", ""))
        default_date = datetime.now(tz).date() + timedelta(days=1)
        try:
            if extracted.get("date"):
                from datetime import date
                default_date = date.fromisoformat(extracted["date"])
        except Exception:
            pass
        deadline_date = st.date_input("Deadline date", value=default_date)
        deadline_time = st.time_input("Deadline time", value=datetime.strptime(extracted.get("time", "23:59"), "%H:%M").time())
        priority_options = ["Low", "Medium", "High"]
        default_priority = extracted.get("priority", "Medium").title()
        priority = st.selectbox("Priority", priority_options,
                                index=priority_options.index(default_priority) if default_priority in priority_options else 1)
        submitted = st.form_submit_button("Save assignment", type="primary")
        if submitted:
            if not title.strip():
                st.error("Please enter an assignment title.")
            else:
                deadline = datetime.combine(deadline_date, deadline_time, tzinfo=tz).isoformat()
                add_assignment(title.strip(), subject.strip(), description.strip(), deadline, priority,
                               get_setting("telegram_chat_id", ""))
                st.success("Assignment saved successfully.")
                st.session_state.pop("ai_extracted", None)
                st.rerun()

with tab_view:
    st.subheader("Your assignments")
    filter_status = st.selectbox("Filter", ["All", "Pending", "Completed"])
    search = st.text_input("Search by title or subject")
    filtered = assignments
    if filter_status != "All":
        filtered = [a for a in filtered if a["status"] == filter_status]
    if search:
        filtered = [a for a in filtered if search.lower() in (a["title"] + " " + a["subject"]).lower()]
    if not filtered:
        st.info("No assignments found. Add your first assignment in the Add assignment tab.")
    for a in filtered:
        deadline = datetime.fromisoformat(a["deadline"]).astimezone(tz)
        is_late = a["status"] == "Pending" and deadline < now
        label = "🔴 OVERDUE" if is_late else ("🟢 COMPLETED" if a["status"] == "Completed" else "🟡 PENDING")
        with st.expander(f"{label} | #{a['id']} | {a['title']} — {deadline.strftime('%d %b %Y, %I:%M %p')}"):
            st.write(f"**Subject:** {a['subject'] or 'Not specified'}")
            st.write(f"**Priority:** {a['priority']}")
            st.write(f"**Description:** {a['description'] or 'No description'}")
            with st.form(f"edit_{a['id']}"):
                st.markdown("**Edit assignment details**")
                edit_title = st.text_input("Title", value=a["title"], key=f"et_{a['id']}")
                edit_subject = st.text_input("Subject", value=a["subject"] or "", key=f"es_{a['id']}")
                edit_description = st.text_area("Description", value=a["description"] or "", key=f"ed_{a['id']}")
                edit_deadline = datetime.fromisoformat(a["deadline"]).astimezone(tz)
                edit_date = st.date_input("Deadline date", value=edit_deadline.date(), key=f"date_{a['id']}")
                edit_time = st.time_input("Deadline time", value=edit_deadline.time().replace(tzinfo=None), key=f"time_{a['id']}")
                edit_priority = st.selectbox("Priority", ["Low", "Medium", "High"],
                    index=["Low", "Medium", "High"].index(a["priority"]), key=f"priority_{a['id']}")
                save_edit = st.form_submit_button("Save changes")
                if save_edit:
                    if not edit_title.strip():
                        st.error("Title cannot be empty.")
                    else:
                        new_deadline = datetime.combine(edit_date, edit_time, tzinfo=tz).isoformat()
                        update_assignment(a["id"], title=edit_title.strip(), subject=edit_subject.strip(),
                                          description=edit_description.strip(), deadline=new_deadline,
                                          priority=edit_priority)
                        st.success("Assignment updated.")
                        st.rerun()
            col1, col2 = st.columns(2)
            with col1:
                if a["status"] == "Pending" and st.button("Mark completed", key=f"done_{a['id']}"):
                    update_assignment(a["id"], status="Completed")
                    st.rerun()
                if a["status"] == "Completed" and st.button("Reopen", key=f"reopen_{a['id']}"):
                    update_assignment(a["id"], status="Pending")
                    st.rerun()
            with col2:
                if st.button("Delete", key=f"delete_{a['id']}"):
                    delete_assignment(a["id"])
                    st.rerun()

with tab_ai:
    st.subheader("AI study assistant")
    if not assignments:
        st.info("Add assignments first to get a personalized study plan.")
    else:
        if st.button("Generate my study plan", type="primary"):
            with st.spinner("Preparing your study plan..."):
                result = generate_study_plan(assignments, now.isoformat())
            st.markdown(result)
        if st.button("Which assignment should I do first?"):
            with st.spinner("Prioritizing your work..."):
                st.markdown(prioritize_assignments(assignments, now.isoformat()))

with tab_help:
    st.subheader("Getting started")
    st.markdown("""
1. Create a Telegram bot using **@BotFather** and copy its token.
2. Copy `.env.example` to `.env` and add your bot token and optional Gemini API key.
3. Install requirements and start the Telegram bot using `python bot.py`.
4. Open the web dashboard using `streamlit run app.py`.
5. In Telegram, open your bot and send `/start`, then `/myid`.
6. Paste the chat ID into the dashboard's Telegram connection settings.
7. Add assignments. The bot checks deadlines automatically and sends reminders.

**Reminder schedule:** 24 hours before, 3 hours before, at the deadline, and once daily while overdue. Each reminder type is sent at most once per assignment.
""")
    st.code("python -m venv .venv\n# Windows:\n.venv\\Scripts\\activate\n# macOS/Linux:\nsource .venv/bin/activate\npip install -r requirements.txt\npython bot.py\n# In another terminal:\nstreamlit run app.py", language="bash")
