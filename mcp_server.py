import os
from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP
from google import genai
from qdrant_client import QdrantClient, models

load_dotenv()

mcp = FastMCP("AetherCore RBAC Knowledge Base")

COLLECTION_NAME = "aethercore_knowledge"
EMBED_MODEL = "gemini-embedding-001"


@mcp.tool()
def query_knowledge_base(query: str, role: str = "customer", pin: str = "") -> str:
    """
    Search the AetherCore enterprise knowledge base with Pre-Retrieval RBAC.
    - role='customer': searches only public categories (3/5).
    - role='manager': requires valid MANAGER_PIN to unlock restricted financial/contract data (5/5).
    """
    clean_role = role.strip().lower()
    if clean_role not in ("customer", "manager"):
        return "Error: role must be 'customer' or 'manager'."

    if clean_role == "manager":
        expected_pin = os.getenv("MANAGER_PIN", "2026")
        if pin.strip() != expected_pin:
            return "Access Denied (401): Invalid Manager PIN."

    ai_client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    qdrant = QdrantClient(
        url=os.environ["QDRANT_URL"],
        api_key=os.environ["QDRANT_API_KEY"],
    )

    embed_resp = ai_client.models.embed_content(
        model=EMBED_MODEL,
        contents=query,
    )
    query_vector = embed_resp.embeddings[0].values

    if clean_role == "customer":
        rbac_filter = models.Filter(
            must=[
                models.FieldCondition(
                    key="access",
                    match=models.MatchValue(value="public"),
                )
            ]
        )
        limit = 3
    else:
        rbac_filter = None
        limit = 5

    results = qdrant.query_points(
        collection_name=COLLECTION_NAME,
        query=query_vector,
        query_filter=rbac_filter,
        limit=limit,
        with_payload=True,
    )

    chunks = []
    for point in results.points:
        payload = point.payload or {}
        cat = payload.get("category", "Unknown")
        access = payload.get("access", "public")
        text = payload.get("text", "")
        chunks.append(f"[{cat} | {access}]\n{text}")

    return "\n\n---\n\n".join(chunks) if chunks else "No matching records found."


if __name__ == "__main__":
    mcp.run()