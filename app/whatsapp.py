import os
from typing import Any, Dict, Optional, Tuple
import httpx

WHATSAPP_VERIFY_TOKEN = os.getenv("WHATSAPP_VERIFY_TOKEN", "")
WHATSAPP_PHONE_NUMBER_ID = os.getenv("WHATSAPP_PHONE_NUMBER_ID", "")
WHATSAPP_ACCESS_TOKEN = os.getenv("WHATSAPP_ACCESS_TOKEN", "")
GRAPH_API_BASE = "https://graph.facebook.com/v20.0"


def verify_webhook(mode: Optional[str], token: Optional[str], challenge: Optional[str]) -> Optional[str]:
    if mode == "subscribe" and token and token == WHATSAPP_VERIFY_TOKEN:
        return challenge or ""
    return None


async def send_whatsapp_text(to_phone_e164: str, message: str) -> Dict[str, Any]:
    if not (WHATSAPP_PHONE_NUMBER_ID and WHATSAPP_ACCESS_TOKEN):
        raise RuntimeError("WhatsApp credentials are not configured")

    url = f"{GRAPH_API_BASE}/{WHATSAPP_PHONE_NUMBER_ID}/messages"
    headers = {
        "Authorization": f"Bearer {WHATSAPP_ACCESS_TOKEN}",
        "Content-Type": "application/json",
    }
    payload = {
        "messaging_product": "whatsapp",
        "to": to_phone_e164,
        "type": "text",
        "text": {"preview_url": False, "body": message},
    }
    async with httpx.AsyncClient(timeout=20.0) as client:
        resp = await client.post(url, headers=headers, json=payload)
        resp.raise_for_status()
        return resp.json()


# Minimal inbound event extractor

def extract_text_message(body: Dict[str, Any]) -> Optional[Dict[str, str]]:
    try:
        entry = body["entry"][0]
        change = entry["changes"][0]
        value = change["value"]
        messages = value.get("messages")
        if not messages:
            return None
        msg = messages[0]
        if msg.get("type") != "text":
            return None
        from_ = msg.get("from")
        text = msg["text"]["body"]
        return {"from": from_, "text": text}
    except Exception:
        return None


def parse_command(text: str) -> Tuple[str, str]:
    lowered = text.strip()
    if lowered.lower().startswith("add "):
        return ("add", lowered[4:].strip())
    if lowered.lower().startswith("search "):
        return ("search", lowered[7:].strip())
    return ("", lowered)
