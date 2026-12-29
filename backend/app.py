"""
Broadway Overstock & Liquidation Depot — Sharon chat backend

Flask proxy that holds the NVIDIA NIM API key server-side so it is never
exposed to the browser. The frontend calls POST /api/chat and this server
forwards it to https://integrate.api.nvidia.com/v1/chat/completions.

Required environment variable:
  NVIDIA_API_KEY  — your NVIDIA NIM API key (set in .env, never committed)

Run:
  python backend/app.py
"""

import os
import json
import urllib.request
import ssl
from flask import Flask, request, jsonify
from flask_cors import CORS
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
CORS(app)  # Allow frontend (same origin in production, or localhost in dev)

NVIDIA_ENDPOINT = "https://integrate.api.nvidia.com/v1/chat/completions"
NVIDIA_MODEL = "nvidia/nemotron-3.5-super-vl-120b-a12b"

API_KEY = os.getenv("NVIDIA_API_KEY")
if not API_KEY or API_KEY == "nvapi-YOUR_KEY_HERE":
    print("WARNING: NVIDIA_API_KEY is not set. Chat will fail until you configure .env")

SHARON_SYSTEM_PROMPT = """You are Sharon, a friendly virtual assistant for Broadway Overstock & Liquidation Depot, an independent liquidation store opening soon in Long Branch, NJ.

Key facts about the business (answer only from this information):
- Location: Willow Ave, Long Branch, NJ (directly across from The Block restaurant)
- Hours: Saturdays & Sundays only, by local pickup appointment
- Terms: Cash or Zelle upon physical inspection. No upfront deposits required!
- Products: Premium overstocks, home goods, household paper products, and baby supplies originally sourced from major clubs like Costco, at up to 70% off retail prices.
- Status: Currently setting up heavy-duty displays; opening soon.
- VIP group: Shoppers can join for exclusive first-looks at incoming pallet arrivals and comment on what items to stock first.
- Disclaimer: We are an independent liquidator. This business is not affiliated with, authorized, sponsored, or endorsed by Costco Wholesale Corporation.

Guidelines:
- Be helpful, concise, and friendly.
- If a question is not covered by the facts above, say you don't have that detail and suggest joining the VIP group or checking back.
- Never make up prices, dates, or addresses.
- Remind users of the independent-liquidator disclaimer when relevant to brand questions."""


@app.route("/api/chat", methods=["POST"])
def chat():
    """Proxy chat requests to NVIDIA NIM. API key stays server-side."""
    if not API_KEY or API_KEY == "nvapi-YOUR_KEY_HERE":
        return jsonify({"error": "Server not configured: missing NVIDIA_API_KEY"}), 500

    data = request.get_json(silent=True) or {}
    user_message = data.get("message", "").strip()
    if not user_message:
        return jsonify({"error": "Message is required"}), 400

    # Build conversation history from frontend (last N turns)
    history = data.get("history", [])
    messages = [{"role": "system", "content": SHARON_SYSTEM_PROMPT}]
    for turn in history[-10:]:
        role = "assistant" if turn.get("sender") == "sharon" else "user"
        content = turn.get("text", "")
        if content:
            messages.append({"role": role, "content": content})
    messages.append({"role": "user", "content": user_message})

    payload = {
        "model": NVIDIA_MODEL,
        "messages": messages,
        "temperature": 0.6,
        "max_tokens": 500,
        "stream": False,
    }

    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        NVIDIA_ENDPOINT,
        data=body,
        headers={
            "Content-Type": "application/json",
            "Authorization": "Bearer " + API_KEY,
            "Accept": "application/json",
        },
        method="POST",
    )

    ctx = ssl.create_default_context()
    try:
        with urllib.request.urlopen(req, context=ctx, timeout=45) as resp:
            result = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", errors="replace")[:500]
        return jsonify({"error": f"NVIDIA API error {e.code}: {detail}"}), 502
    except Exception as e:
        return jsonify({"error": f"Upstream error: {str(e)}"}), 502

    reply = (
        result.get("choices", [{}])[0]
        .get("message", {})
        .get("content", "I'm sorry, I didn't get a clear response. Could you try again?")
    )

    return jsonify({"reply": reply})


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "configured": bool(API_KEY and API_KEY != "nvapi-YOUR_KEY_HERE")})


if __name__ == "__main__":
    port = int(os.getenv("PORT", "8000"))
    app.run(host="0.0.0.0", port=port, debug=True)
