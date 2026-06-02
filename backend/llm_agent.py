"""
Gemini-powered agent that translates plain-English prompts into HayabusaParams.
Uses the new google-genai SDK.
"""
import os
import json
import logging
from dotenv import load_dotenv

load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), ".env"))

from google import genai
from google.genai import types
from backend.models import HayabusaParams, HayabusaCommand

logger = logging.getLogger(__name__)

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")

SYSTEM_PROMPT = """
You are a Windows event log analysis assistant. The user will describe what they want to find in Windows event logs.
Your job is to return a JSON object that maps their request to a Hayabusa scan command.

Available commands:
- "csv-timeline": Full threat detection timeline. Use for general analysis, suspicious events, threats, IOCs.
- "search": Keyword search across all events. Use when user mentions a specific tool name or string to find.
- "logon-summary": Summary of logon/logoff activity. Use for login failures, who logged in, authentication events.
- "eid-metrics": Event ID frequency statistics. Use for "what events are most common", "event statistics".

Available filters (all optional):
- min_level: "informational" | "low" | "medium" | "high" | "critical"
- timeline_start: "YYYY-MM-DD"
- timeline_end: "YYYY-MM-DD"
- keyword: string — required if command is "search"
- include_computer: string — filter to a specific computer name

Rules:
- Return ONLY valid JSON, no explanation, no markdown code fences.
- If user mentions a specific tool (mimikatz, lsass, powershell, etc.) use "search" with keyword.
- If user asks about logins/authentication use "logon-summary".
- If user asks about event statistics use "eid-metrics".
- Otherwise default to "csv-timeline".
- "top 10 suspicious" or "most suspicious" → csv-timeline with min_level: "high"
- If user mentions "critical" → min_level: "critical"
- If user mentions "high" → min_level: "high"
- If user mentions "medium" → min_level: "medium"

Example outputs:
{"command": "csv-timeline", "min_level": "high"}
{"command": "search", "keyword": "mimikatz"}
{"command": "logon-summary"}
{"command": "eid-metrics"}
"""


def prompt_to_params(prompt: str) -> HayabusaParams:
    if not GEMINI_API_KEY:
        logger.warning("GEMINI_API_KEY not set — using default params")
        return HayabusaParams()

    try:
        client = genai.Client(api_key=GEMINI_API_KEY)

        response = client.models.generate_content(
            model="gemini-2.5-flash",
            config=types.GenerateContentConfig(system_instruction=SYSTEM_PROMPT),
            contents=prompt,
        )

        raw = response.text.strip()
        logger.info("LLM raw response: %s", raw)

        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
            raw = raw.strip()

        data = json.loads(raw)
        logger.info("LLM parsed params: %s", data)

        return HayabusaParams(
            command=HayabusaCommand(data.get("command", "csv-timeline")),
            min_level=data.get("min_level"),
            timeline_start=data.get("timeline_start"),
            timeline_end=data.get("timeline_end"),
            keyword=data.get("keyword"),
            include_computer=data.get("include_computer"),
        )

    except Exception as e:
        logger.error("LLM agent error: %s — falling back to default scan", e)
        return HayabusaParams()
