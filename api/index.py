import os
import time
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from google import genai
from google.genai import types
from google.genai.errors import ServerError
from qdrant_client import QdrantClient, models

load_dotenv()

app = FastAPI(title="AetherCore RBAC Enterprise Assistant")

COLLECTION_NAME = "aethercore_knowledge"
EMBED_MODEL = "gemini-embedding-001"
CHAT_MODELS = ["gemini-3.5-flash-lite", "gemini-3.8-flash"]


class PinRequest(BaseModel):
    pin: str


class ChatRequest(BaseModel):
    message: str
    role: str = "customer"   # "customer" or "manager"
    pin: str = ""


def get_clients():
    ai_client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    qdrant = QdrantClient(
        url=os.environ["QDRANT_URL"],
        api_key=os.environ["QDRANT_API_KEY"],
    )
    return ai_client, qdrant


def generate_with_fallback(ai_client, prompt: str, system_instruction: str) -> str:
    last_error = None
    for model_name in CHAT_MODELS:
        for attempt in range(2):
            try:
                resp = ai_client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        system_instruction=system_instruction,
                        temperature=0.2,
                    ),
                )
                return resp.text
            except ServerError as e:
                last_error = e
                time.sleep(1.5)
    raise HTTPException(
        status_code=503,
        detail=f"Gemini models temporarily busy. Please retry in a moment. ({last_error})",
    )


@app.post("/api/verify-pin")
def verify_pin(req: PinRequest):
    expected_pin = os.getenv("MANAGER_PIN", "2026")
    if req.pin.strip() != expected_pin:
        raise HTTPException(status_code=401, detail="Invalid Manager PIN.")
    return {"authenticated": True, "scope": "Full Executive Scope (5/5 Categories)"}


@app.post("/api/chat")
def chat(req: ChatRequest):
    role = req.role.strip().lower()
    if role not in ("customer", "manager"):
        raise HTTPException(status_code=400, detail="Role must be 'customer' or 'manager'.")

    # 1. Verify Manager PIN before querying the database
    if role == "manager":
        expected_pin = os.getenv("MANAGER_PIN", "2026")
        if req.pin.strip() != expected_pin:
            raise HTTPException(status_code=401, detail="Invalid Manager PIN.")

    ai_client, qdrant = get_clients()

    # 2. Convert the user's question into an embedding vector
    embed_resp = ai_client.models.embed_content(
        model=EMBED_MODEL,
        contents=req.message,
    )
    query_vector = embed_resp.embeddings[0].values

    # 3. Pre-Retrieval RBAC Filter (Enforced inside Qdrant Cloud)
    if role == "customer":
        rbac_filter = models.Filter(
            must=[
                models.FieldCondition(
                    key="access",
                    match=models.MatchValue(value="public"),
                )
            ]
        )
        search_limit = 3
        scope_label = "Public Scope (3/5 Categories)"
    else:
        rbac_filter = None
        search_limit = 5
        scope_label = "Full Executive Scope (5/5 Categories)"

    results = qdrant.query_points(
        collection_name=COLLECTION_NAME,
        query=query_vector,
        query_filter=rbac_filter,
        limit=search_limit,
        with_payload=True,
    )

    retrieved_chunks = []
    matched_categories = []
    for point in results.points:
        payload = point.payload or {}
        cat = payload.get("category", "Unknown")
        access = payload.get("access", "public")
        text = payload.get("text", "")
        matched_categories.append(f"{cat} [{access}]")
        retrieved_chunks.append(f"--- Category: {cat} (Access: {access}) ---\n{text}")

    context_block = "\n\n".join(retrieved_chunks)

    # 4. Generate a role-aware grounded response using Gemini
    if role == "manager":
        system_instruction = (
            "You are the official Enterprise AI Assistant for AetherCore Systems. "
            "The current user is an authenticated Manager/Owner with full executive clearance. "
            "Answer the user's question accurately and thoroughly using ALL Authorized Context provided below, "
            "including restricted financial and client contract data. "
            "If the context does not contain the answer, state that the information is not in the company records."
        )
    else:
        system_instruction = (
            "You are the official Enterprise AI Assistant for AetherCore Systems. "
            "The current user is in Customer mode (public access only). "
            "Answer the user's question using ONLY the Authorized Context provided below. "
            "If the context does not contain the answer, do NOT guess or fabricate numbers. "
            "Instead, state clearly: 'I do not have access to that information under your current Customer permission level. "
            "Please switch to Manager / Owner mode with an authorized PIN to view restricted operational data.'"
        )

    prompt = f"Authorized Context:\n{context_block}\n\nUser Question: {req.message}"
    reply_text = generate_with_fallback(ai_client, prompt, system_instruction)

    return {
        "reply": reply_text,
        "role": role,
        "scope": scope_label,
        "searched_categories": matched_categories,
    }


@app.get("/", response_class=HTMLResponse)
def serve_home():
    html_path = os.path.join(os.path.dirname(__file__), "..", "public", "index.html")
    if os.path.exists(html_path):
        with open(html_path, "r", encoding="utf-8") as f:
            return f.read()
    return "<h3>AetherCore RBAC Backend is live!</h3><p>Test the API at <a href='/docs'>/docs</a>.</p>"