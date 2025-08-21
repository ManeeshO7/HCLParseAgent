# bridge.py
import os
import json
import time
import logging
import httpx
from copy import deepcopy
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s"
)
log = logging.getLogger("bridge")

ADK_BASE_URL        = os.getenv("ADK_BASE_URL", "http://localhost:8000")
ADK_RUN_PATH        = os.getenv("ADK_RUN_PATH", "/run")
ADK_APP_NAME        = os.getenv("ADK_APP_NAME", "app")
ADK_USER_ID         = os.getenv("ADK_USER_ID", "servicenow-webhook")
ADK_DEFAULT_SESSION = os.getenv("ADK_SESSION_ID", "cr-session")

SESS_BASE = f"{ADK_BASE_URL.rstrip('/')}/apps/{ADK_APP_NAME}/users/{ADK_USER_ID}/sessions"


LAST = {"adk_url": None, "adk_payload": None}

app = FastAPI(title="ServiceNow → ADK Bridge")

async def ensure_session_exists(session_id: str):
    async with httpx.AsyncClient(timeout=10) as client:
        try:
            r = await client.get(f"{SESS_BASE}/{session_id}")
            if r.status_code == 200:
                log.info("SESSION ok sid=%s", session_id)
                return
        except Exception as e:
            log.debug("SESSION check error sid=%s err=%s", session_id, e)

        try:
            r = await client.post(f"{SESS_BASE}/{session_id}", json={})
            if r.status_code in (200, 201):
                log.info("SESSION created sid=%s", session_id)
                return
            else:
                log.warning("SESSION create failed sid=%s status=%s text=%s",
                            session_id, r.status_code, r.text[:500])
        except Exception as e:
            log.warning("SESSION create exception sid=%s err=%s", session_id, e)


def normalize_for_session(raw: dict) -> dict:
    src = raw.get("body") if isinstance(raw.get("body"), dict) else raw
    n = {
        "change_id":         src.get("number"),
        "sys_id":            src.get("sys_id"),
        "short_description": src.get("short_description"),
        "table":             src.get("table") or "change_request",
        "state":             src.get("state_display") or src.get("state"),
    }
    return {k: v for k, v in n.items() if v is not None}

@app.get("/healthz")
async def healthz():
    return {"ok": True}

@app.get("/debug/last")
async def debug_last():
    """
    Returns:
      - adk_url: where we posted
      - adk_payload: the ADK envelope, but with parts[0] containing {"json": <object>}
        instead of {"text": "<string>"} for readability.
    """
    return LAST

@app.post("/servicenow/webhook")
async def servicenow_webhook(req: Request):
    """
    1) Parse incoming CR.
    2) Derive session id.
    3) Forward RAW payload as minified JSON string in newMessage.parts[0].text (wire format).
    4) Retry once if session missing.
    5) Store a debug snapshot that shows an object in parts[0] instead of a string.
    """
    t0 = time.time()
    try:
        raw = await req.json()
    except Exception:
        try:
            form = await req.form()
            raw = dict(form)
        except Exception as e:
            log.exception("WEBHOOK invalid payload")
            raise HTTPException(status_code=400, detail=f"Invalid payload: {e}") from e

    n = normalize_for_session(raw)
    session_key = n.get("change_id") or n.get("sys_id") or ADK_DEFAULT_SESSION
    session_id = f"cr-{session_key}"

    # Wire payload to ADK: keep as a single-line JSON string
    text_minified = json.dumps(raw, separators=(",", ":"), ensure_ascii=False)

    adk_payload_wire = {
        "appName": ADK_APP_NAME,
        "userId": ADK_USER_ID,
        "sessionId": session_id,
        "newMessage": {
            # role intentionally omitted per your request
            "parts": [ { "text": text_minified } ]
        },
        "streaming": False
    }

    url = f"{ADK_BASE_URL.rstrip('/')}{ADK_RUN_PATH}"
    log.info('WEBHOOK in change=%s sys=%s session=%s short="%s"',
             n.get("change_id"), n.get("sys_id"), session_id, n.get("short_description"))

    event_ids = []
    try:
        async with httpx.AsyncClient(timeout=20) as client:
            resp = await client.post(url, json=adk_payload_wire)
            text_for_check = resp.text

            if resp.status_code in (400, 404) and "Session not found" in text_for_check:
                log.info("RUN retry after session create sid=%s", session_id)
                await ensure_session_exists(session_id)
                resp = await client.post(url, json=adk_payload_wire)
                text_for_check = resp.text

            # Build a DEBUG-ONLY view that swaps the string for an object
            adk_payload_debug = deepcopy(adk_payload_wire)
            adk_payload_debug["newMessage"]["parts"] = [ { "json": raw } ]

            LAST.update({
                "adk_url": url,
                "adk_payload": adk_payload_debug
            })

            if resp.status_code // 100 != 2:
                log.warning("RUN error status=%s", resp.status_code)
                raise HTTPException(status_code=502, detail=f"ADK returned {resp.status_code}: {text_for_check[:1000]}")

            # Optional: collect event IDs if ADK returns a list
            try:
                data = resp.json()
                if isinstance(data, list):
                    event_ids = [ev.get("id") for ev in data if isinstance(ev, dict) and ev.get("id")]
            except Exception:
                event_ids = []

    except httpx.RequestError as e:
        log.exception("RUN request error")
        raise HTTPException(status_code=502, detail=f"ADK request error: {e}") from e

    dt_ms = (time.time() - t0) * 1000
    log.info('WEBHOOK done change=%s sys=%s session=%s dt_ms=%.1f',
             n.get("change_id"), n.get("sys_id"), session_id, dt_ms)

    return JSONResponse({
        "status": "forwarded",
        "session_id": session_id,
        "adk_event_ids": event_ids
    })



