import os
import time
import json
from flask import request, jsonify, session
from . import ai_bp

# ---------------------------------------------------------------------------
# Gemini integration
# ---------------------------------------------------------------------------



def _call_gemini(transcript: str) -> str:
    """Send transcript to Google Gemini with a bounded request timeout."""

    from datetime import datetime, timedelta, timezone
    from google import genai
    from google.genai import types

    api_key = os.getenv('GEMINI_API_KEY')

    if not api_key:
        raise RuntimeError('GEMINI_API_KEY not configured')

    today = datetime.now(
        timezone(timedelta(hours=5, minutes=30))
    ).date()

    today_str = today.isoformat()

    prompt = f"""
You are an intelligent task management assistant.

Today's date is {today_str}.

Convert the user's instruction into a well-organized task.

Return ONLY a valid JSON object with exactly these four keys:

{{
    "title": "A short task title",
    "description": "A meaningful description",
    "priority": "low, medium, or high",
    "due_date": "YYYY-MM-DD or null"
}}

RULES:

1. TITLE:
- Create a short, clear title.
- Maximum 200 characters.

2. DESCRIPTION:
- ALWAYS generate a meaningful description.
- Never return null or an empty string.
- Write 1-3 useful sentences explaining the work.
- Include relevant next steps.
- Do not invent unsupported details.

3. PRIORITY:
- Use low, medium, or high.
- Follow the user's stated priority.
- Otherwise choose an appropriate priority.
- Default to medium.

4. DUE DATE:
- Convert relative dates using today's date: {today_str}.
- "In 2 days" means today's date plus 2 calendar days.
- "Tomorrow" means today's date plus 1 day.
- "Next week" means 7 calendar days from today.
- Return YYYY-MM-DD format.
- If no deadline is mentioned, return null.
- Never invent a deadline.

IMPORTANT:
- Do not omit any key.
- Description must always contain meaningful text.
- Return valid JSON only.
- Do not use Markdown code fences.
- Do not include explanations outside the JSON.

User's instruction:
{transcript}
"""

    try:
        with genai.Client(
            api_key=api_key,

            http_options=types.HttpOptions(
                timeout=60000,
                retry_options=types.HttpRetryOptions(
                   attempts=2,
                   initial_delay=1.0,
                   max_delay=3.0
               )
            )

            


        ) as client:

            response = client.models.generate_content(
                model='gemini-3.8-flash',
                contents=prompt
            )

            if not response.text:
                raise RuntimeError('Gemini returned an empty response')

            return response.text

    except Exception as e:
        raise RuntimeError(
            f'Gemini request failed: {type(e).__name__}: {e}'
        ) from e




# ---------------------------------------------------------------------------
# Groq integration
# ---------------------------------------------------------------------------


def _call_groq(transcript: str) -> str:
    """Send transcript to Groq and return response text."""

    api_key = os.getenv('GROQ_API_KEY')

    if not api_key:
        raise RuntimeError('GROQ_API_KEY not configured')

    try:
        from groq import Groq
    except ImportError as e:
        raise RuntimeError('groq package is not installed') from e

    client = Groq(api_key=api_key)

    prompt = f"""
You are an intelligent task management assistant.

Convert the user's spoken instruction into a well-organized task.

Return ONLY a valid JSON object with these four keys:

1. title:
   - A short, clear task title.
   - Maximum 200 characters.

2. description:
   - ALWAYS generate a meaningful description.
   - Never return null or an empty string.
   - Write 1-3 sentences.
   - Explain what needs to be done and include useful next steps.
   - If the user provides detailed instructions, preserve them.
   - If the instruction is short, create a concise and relevant
     description without inventing unsupported facts.

3. priority:
   - Must be low, medium, or high.
   - Use the user's stated priority if available.
   - Otherwise choose an appropriate priority.
   - Default to medium.

4. due_date:
   - Format: YYYY-MM-DD.
   - Use null if no deadline is mentioned.
   - Never invent a deadline.

IMPORTANT:
- Do not omit any of the four keys.
- Description must always contain meaningful text.
- Do not include explanations outside the JSON.
- Do not use Markdown code fences.

Example output:

{{
    "title": "Complete Python Assignment",
    "description": "Finish the pending Python assignment.
    Review the questions, write and test the solutions,
    and verify the work before submission.",
    "priority": "high",
    "due_date": null
}}

User's instruction:
{transcript}
"""

    response = client.chat.completions.create(
        model='openai/gpt-oss-20b',
        messages=[
            {
                'role': 'system',
                'content': 'You extract tasks and return accurate JSON.'
            },
            {
                'role': 'user',
                'content': prompt
            }
        ],
        temperature=0,
    )

    content = response.choices[0].message.content

    if not content:
        raise RuntimeError('Groq returned an empty response')

    return content



# ---------------------------------------------------------------------------
# Validation of AI-generated JSON
# ---------------------------------------------------------------------------

ALLOWED_PRIORITIES = {"low", "medium", "high"}


def _validate_extracted(task_dict: dict) -> dict:
    from ..tasks.routes import parse_and_validate_due_date

    """Validate and normalize the dictionary returned by the AI."""

    title = task_dict.get('title')

    if not title or not isinstance(title, str):
        raise ValueError('title is required and must be a string')

    title = title.strip()

    if not (1 <= len(title) <= 200):
        raise ValueError('title must be between 1 and 200 characters')

    description = task_dict.get('description')

    if description is not None and not isinstance(description, str):
        raise ValueError('description must be a string or null')

    priority = task_dict.get('priority', 'medium')

    if not isinstance(priority, str):
        raise ValueError('priority must be a string')

    priority = priority.lower()

    if priority not in ALLOWED_PRIORITIES:
        priority = 'medium'

    raw_due = task_dict.get('due_date')

    if raw_due is None:
        due_date = None
    else:
        if not isinstance(raw_due, str):
            raise ValueError(
                'due_date must be a string in YYYY-MM-DD format or null'
            )

        try:
            due_date = parse_and_validate_due_date(raw_due)
        except Exception as e:
            raise ValueError('invalid due_date format') from e

    return {
        'title': title,
        'description': description,
        'priority': priority,
        'due_date': due_date,
    }


# ---------------------------------------------------------------------------
# Route implementation
# ---------------------------------------------------------------------------

@ai_bp.route('/extract-task', methods=['POST'])
def extract_task():

    if not session.get('user_id'):
        return jsonify({'error': 'Not logged in'}), 401

    data = request.get_json(silent=True) or {}

    transcript = data.get('transcript', '').strip()
    provider = data.get('provider', '').lower()

    if not transcript:
        return jsonify({'error': 'transcript is required'}), 400

    if provider not in {'gemini', 'groq'}:
        return jsonify({
            'error': "provider must be 'gemini' or 'groq'"
        }), 400

    start = time.time()

    try:
        if provider == 'gemini':
            raw_response = _call_gemini(transcript)
        else:
            raw_response = _call_groq(transcript)

    except Exception as exc:
        return jsonify({
            'error': f'AI provider error: {str(exc)}'
        }), 502

    latency = time.time() - start

    try:
        parsed = json.loads(raw_response)

    except json.JSONDecodeError:
        import re

        match = re.search(r"\{.*\}", raw_response, re.DOTALL)

        if match:
            try:
                parsed = json.loads(match.group(0))
            except Exception:
                return jsonify({
                    'error': 'AI response could not be parsed as JSON'
                }), 502
        else:
            return jsonify({
                'error': 'AI response is not valid JSON'
            }), 502

    try:
        task = _validate_extracted(parsed)

    except Exception as exc:
        return jsonify({
            'error': f'Invalid AI output: {str(exc)}'
        }), 400

    return jsonify({
        'provider': provider,
        'latency_seconds': round(latency, 3),
        'task': task,
    })
