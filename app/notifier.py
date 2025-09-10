import json
from typing import List, Optional

import requests
from twilio.rest import Client as TwilioClient

from .config import Config


def send_whatsapp_via_twilio(message: str, to_numbers: List[str], config: Config = Config()) -> dict:
    if not (config.TWILIO_ACCOUNT_SID and config.TWILIO_AUTH_TOKEN and config.TWILIO_WHATSAPP_FROM):
        return {"status": "skipped", "reason": "Twilio credentials not configured"}
    client = TwilioClient(config.TWILIO_ACCOUNT_SID, config.TWILIO_AUTH_TOKEN)
    results = []
    for num in to_numbers:
        try:
            msg = client.messages.create(
                body=message,
                from_=config.TWILIO_WHATSAPP_FROM,
                to=f"whatsapp:{num}" if not num.startswith("whatsapp:") else num,
            )
            results.append({"to": num, "sid": msg.sid, "status": msg.status})
        except Exception as e:
            results.append({"to": num, "error": str(e)})
    return {"status": "ok", "provider": "twilio", "results": results}


def send_whatsapp_via_meta(message: str, to_numbers: List[str], config: Config = Config()) -> dict:
    if not (config.META_WHATSAPP_PHONE_NUMBER_ID and config.META_WHATSAPP_ACCESS_TOKEN):
        return {"status": "skipped", "reason": "Meta WhatsApp credentials not configured"}
    url = f"https://graph.facebook.com/v19.0/{config.META_WHATSAPP_PHONE_NUMBER_ID}/messages"
    headers = {
        "Authorization": f"Bearer {config.META_WHATSAPP_ACCESS_TOKEN}",
        "Content-Type": "application/json",
    }
    results = []
    for num in to_numbers:
        payload = {
            "messaging_product": "whatsapp",
            "to": num.replace("whatsapp:", "").replace("+", ""),
            "type": "text",
            "text": {"body": message},
        }
        try:
            resp = requests.post(url, headers=headers, data=json.dumps(payload), timeout=15)
            results.append({"to": num, "status_code": resp.status_code, "response": resp.text})
        except Exception as e:
            results.append({"to": num, "error": str(e)})
    return {"status": "ok", "provider": "meta", "results": results}


def broadcast_alert(message: str, recipients: List[str], config: Config = Config(), provider: Optional[str] = None) -> dict:
    """Send message to recipients using preferred provider.

    provider: 'twilio' | 'meta' | None (auto-choose by available credentials)
    """
    chosen = provider
    if chosen is None:
        if config.TWILIO_ACCOUNT_SID and config.TWILIO_AUTH_TOKEN and config.TWILIO_WHATSAPP_FROM:
            chosen = "twilio"
        elif config.META_WHATSAPP_PHONE_NUMBER_ID and config.META_WHATSAPP_ACCESS_TOKEN:
            chosen = "meta"
        else:
            return {"status": "skipped", "reason": "No WhatsApp provider configured"}

    if chosen == "twilio":
        return send_whatsapp_via_twilio(message, recipients, config)
    if chosen == "meta":
        return send_whatsapp_via_meta(message, recipients, config)
    return {"status": "skipped", "reason": f"Unknown provider {chosen}"}


