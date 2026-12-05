"""Tiny wrapper around Grok (OpenAI-compatible API). Everything model-related lives here."""
import json
import os

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

_client = None


def client():
    global _client
    if _client is None:
        _client = OpenAI(
            api_key=os.environ["GROK_API_KEY"],
            base_url=os.getenv("GROK_BASE_URL", "https://api.x.ai/v1"),
        )
    return _client


def ask_json(system: str, user: str) -> dict:
    """Send a prompt, get a parsed JSON dict back."""
    resp = client().chat.completions.create(
        model=os.getenv("GROK_MODEL", "grok-4"),
        messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
        response_format={"type": "json_object"},
        temperature=0,
    )
    return json.loads(resp.choices[0].message.content)
