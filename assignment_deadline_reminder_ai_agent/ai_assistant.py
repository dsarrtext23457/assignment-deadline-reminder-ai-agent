
import os
import json
from dotenv import load_dotenv

load_dotenv()


# ---------------- GEMINI CLIENT ----------------

def _client():
    key = os.getenv("GEMINI_API_KEY", "").strip()

    if not key:
        return None

    try:
        from google import genai
        return genai.Client(api_key=key)

    except Exception as exc:
        print("Gemini client error:", exc)
        return None


# ---------------- GEMINI AI GENERATION ----------------

def _generate(prompt):
    client = _client()

    if not client:
        return None

    try:
        model = os.getenv(
            "GEMINI_MODEL",
            "gemini-3.5-flash-lite"
        )

        response = client.interactions.create(
            model=model,
            input=prompt
        )

        result = response.output_text

        if not result:
            return None

        return result.strip()

    except Exception as exc:
        error = f"AI service error: {exc}"
        print(error)
        return error


# ---------------- ASSIGNMENT DETAIL EXTRACTION ----------------

def parse_assignment_text(text):

    if not text.strip():
        return None

    prompt = f"""
You are an academic assignment information extraction assistant.

Extract assignment details from the following user description.

Return ONLY valid JSON with these keys:

{{
    "title": "Assignment title",
    "subject": "Subject name",
    "description": "Assignment description",
    "date": "YYYY-MM-DD",
    "time": "HH:MM",
    "priority": "Low, Medium, or High"
}}

Rules:
1. Do not invent missing information.
2. If date is missing, return an empty string.
3. If time is missing, use 23:59.
4. Priority must be Low, Medium, or High.
5. Return valid JSON only.

User description:
{text}
"""

    result = _generate(prompt)

    if not result or result.startswith("AI service error"):
        return None

    try:
        cleaned = result.strip()

        if cleaned.startswith("```"):
            cleaned = cleaned.replace("```json", "", 1)
            cleaned = cleaned.replace("```", "").strip()

        data = json.loads(cleaned)

        return {
            "title": data.get("title", ""),
            "subject": data.get("subject", ""),
            "description": data.get("description", ""),
            "date": data.get("date", ""),
            "time": data.get("time", "23:59"),
            "priority": data.get("priority", "Medium")
        }

    except Exception as exc:
        print("Assignment extraction error:", exc)
        return None


# ---------------- RULE-BASED FALLBACK ----------------

def fallback_study_plan(pending):

    ordered = sorted(
        pending,
        key=lambda a: (
            a["deadline"],
            0 if a["priority"] == "High" else 1
        )
    )

    lines = [
        "### Suggested Study Plan",
        "",
        "Gemini AI is unavailable. Here is a rule-based plan:",
        ""
    ]

    for i, assignment in enumerate(ordered, 1):

        lines.append(
            f"{i}. **{assignment['title']}**"
            f" ({assignment['subject'] or 'No subject'})"
        )

        lines.append(
            f"   - Deadline: {assignment['deadline']}"
        )

        lines.append(
            f"   - Priority: {assignment['priority']}"
        )

        lines.append("")

    return "\n".join(lines)


# ---------------- AI STUDY PLAN ----------------

def generate_study_plan(assignments, now_iso):

    pending = [
        a for a in assignments
        if a["status"] == "Pending"
    ]

    if not pending:
        return "You have no pending assignments. Great work!"

    prompt = f"""
You are an intelligent academic study planning assistant.

Current date and time:
{now_iso}

Student's pending assignments:
{json.dumps(pending, ensure_ascii=False, indent=2)}

Your task:

1. Identify the most urgent assignment.
2. Consider deadlines and priority.
3. Arrange assignments in the best working order.
4. Break large assignments into smaller tasks.
5. Create a realistic study schedule.
6. Include short breaks.
7. Highlight overdue assignments.
8. Give practical recommendations.

Important:
- Do not invent assignment requirements.
- Do not change assignment deadlines.
- Use simple English.
- Make the plan easy for a university student to follow.
- Format your response using Markdown.

Generate the student's personalized study plan.
"""

    result = _generate(prompt)

    if not result or result.startswith("AI service error"):
        return fallback_study_plan(pending)

    return result


# ---------------- ASSIGNMENT PRIORITIZATION ----------------

def prioritize_assignments(assignments, now_iso):

    return generate_study_plan(
        assignments,
        now_iso
    )
