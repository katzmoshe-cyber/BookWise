import os
from fastapi import FastAPI, HTTPException
from fastapi import Body
from .schemas import AddTextRequest, AddTextResponse, SearchRequest, SearchResponse, SearchHit
from fastapi import Request, Response, Query
from . import whatsapp
from dotenv import load_dotenv
from . import db

load_dotenv()

app = FastAPI(title="WhatsApp Integration API", version="0.1.0")


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.on_event("startup")
def on_startup():
    db.init_db()


# Simple helpers will be used by endpoints added next.


@app.post("/add", response_model=AddTextResponse)
def add_text_endpoint(payload: AddTextRequest = Body(...)):
    text = payload.text.strip()
    if not text:
        raise HTTPException(status_code=400, detail="Text must not be empty")
    row_id = db.add_text(text)
    return AddTextResponse(id=row_id, text=text)


@app.post("/search", response_model=SearchResponse)
def search_endpoint(payload: SearchRequest = Body(...)):
    query = payload.query.strip()
    if not query:
        raise HTTPException(status_code=400, detail="Query must not be empty")
    hits_raw = db.search_text(query, limit=payload.limit)
    hits = [SearchHit(id=i, text=t) for i, t in hits_raw]
    return SearchResponse(hits=hits)


@app.get("/webhook/whatsapp")
def whatsapp_webhook_verify(
    hub_mode: str | None = Query(None, alias="hub.mode"),
    hub_verify_token: str | None = Query(None, alias="hub.verify_token"),
    hub_challenge: str | None = Query(None, alias="hub.challenge"),
):
    challenge_out = whatsapp.verify_webhook(hub_mode, hub_verify_token, hub_challenge)
    if challenge_out is not None:
        return Response(content=challenge_out, media_type="text/plain")
    raise HTTPException(status_code=403, detail="Verification failed")


@app.post("/webhook/whatsapp")
async def whatsapp_webhook_receive(request: Request):
    body = await request.json()
    inbound = whatsapp.extract_text_message(body)
    if inbound is None:
        return {"received": True}
    # Add text to DB and echo acknowledgement via WhatsApp
    text = inbound["text"].strip()
    sender = inbound["from"]
    cmd, rest = whatsapp.parse_command(text)
    reply: str
    if cmd == "add":
        if not rest:
            reply = "Usage: add <text>"
        else:
            db.add_text(rest)
            reply = "Added."
    elif cmd == "search":
        if not rest:
            reply = "Usage: search <query>"
        else:
            hits = db.search_text(rest, limit=5)
            if not hits:
                reply = "No matches."
            else:
                lines = [f"#{i} {t}" for i, t in hits]
                reply = "Matches:\n" + "\n".join(lines)
    else:
        # default behavior: store text
        if text:
            db.add_text(text)
        reply = "Received. Use 'add <text>' or 'search <query>'."
    try:
        await whatsapp.send_whatsapp_text(sender, reply[:1500])
    except Exception:
        # Ignore send errors to avoid retries; in production, log this
        pass
    return {"received": True}
