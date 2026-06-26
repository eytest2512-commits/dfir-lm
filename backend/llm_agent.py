
import os
import re
import json
import logging
from dotenv import load_dotenv

load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), ".env"))

import httpx
from openai import OpenAI
from backend.models import HayabusaParams, HayabusaCommand

logger = logging.getLogger(__name__)

LLM_PROVIDER = os.environ.get("LLM_PROVIDER", "groq")

# Local Ollama (default)
OLLAMA_URL   = os.environ.get("OLLAMA_URL", "")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "qwen3:14b")

# Groq fallback
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "")
GROQ_MODEL   = os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile")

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
- "top suspicious" or "most suspicious" or "critical events" → csv-timeline with min_level: "high"
- If user mentions "critical" → min_level: "critical"
- If user mentions "high" → min_level: "high"
- If user mentions "medium" → min_level: "medium"

Example outputs:
{"command": "csv-timeline", "min_level": "high"}
{"command": "search", "keyword": "mimikatz"}
{"command": "logon-summary"}
{"command": "eid-metrics"}
"""


def _get_client() -> tuple:
    """Return (OpenAI client, model name) for the configured provider."""
    if LLM_PROVIDER == "local":
        if not OLLAMA_URL:
            raise ValueError("OLLAMA_URL not set in backend/.env")
        # Use verify=False to bypass corporate SSL inspection (Fortinet etc.)
        # Set browser-like User-Agent to pass Cloudflare bot checks on quick tunnels
        http_client = httpx.Client(
            verify=False,
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
        )
        client = OpenAI(base_url=f"{OLLAMA_URL}/v1", api_key="ollama", http_client=http_client)
        return client, OLLAMA_MODEL
    else:
        if not GROQ_API_KEY:
            raise ValueError("GROQ_API_KEY not set in backend/.env")
        client = OpenAI(base_url="https://api.groq.com/openai/v1", api_key=GROQ_API_KEY)
        return client, GROQ_MODEL


def prompt_to_params(prompt: str) -> HayabusaParams:
    try:
        client, model = _get_client()

        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user",   "content": prompt},
            ],
            temperature=0,
            max_tokens=512,
        )

        raw = response.choices[0].message.content.strip()
        logger.info("LLM raw response: %s", raw)

        # Strip Qwen3 thinking tokens <think>...</think>
        raw = re.sub(r"<think>.*?</think>", "", raw, flags=re.DOTALL).strip()

        # Strip markdown fences if present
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
