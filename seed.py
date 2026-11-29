import os
from dotenv import load_dotenv
from google import genai
from qdrant_client import QdrantClient, models

load_dotenv()

COLLECTION_NAME = "aethercore_knowledge"

DOCUMENTS = [
    {
        "id": 1,
        "category": "Products & Solutions",
        "access": "public",
        "text": (
            "AetherCore Systems provides four core enterprise offerings: "
            "(1) AetherFlow AI — an agentic workflow automation suite for healthcare claims and retail supply chains; "
            "(2) LegacyBridge — automated mainframe-to-cloud software modernization; "
            "(3) NexusConnect — enterprise ERP/CRM system integration middleware; and "
            "(4) Custom AI Application Engineering. Platform licensing starts at $1,200/month for mid-market teams "
            "and $4,500/month for Enterprise Unlimited seats."
        ),
    },
    {
        "id": 2,
        "category": "Support & Service Operations",
        "access": "public",
        "text": (
            "AetherCore Support & Service Operations runs 24/7/365 across Dhaka, Seoul, and Frankfurt hubs. "
            "Standard Enterprise SLA guarantees a 15-minute response for Severity-1 production outages, "
            "2-hour response for Severity-2 integration degradations, and a 99.95% platform uptime commitment. "
            "Scheduled maintenance windows occur Sundays 02:00-04:00 UTC."
        ),
    },
    {
        "id": 3,
        "category": "Projects & Implementations",
        "access": "public",
        "text": (
            "Standard enterprise implementations follow AetherCore's 6-week Agile Delivery Blueprint: "
            "Week 1-2 Discovery & Architecture Mapping, Week 3-4 Sandbox System Integration & Data Migration, "
            "Week 5 UAT & Security Compliance Audit (HIPAA/SOC2), and Week 6 Production Cutover & Team Training. "
            "Pre-built connectors are available for SAP S/4HANA, Salesforce, Epic EHR, and Shopify Plus."
        ),
    },
    {
        "id": 4,
        "category": "Customers & Contracts",
        "access": "restricted",
        "text": (
            "CONFIDENTIAL CLIENT & CONTRACT LEDGER: "
            "(1) MedCare Health Network — 3-year contract valued at $1.45M/year, renewal due Q2 2027, flagged 'Medium Risk' "
            "due to custom HL7 integration delays carrying a $25,000/week SLA penalty clause; "
            "(2) FinTrust Bank PLC — $980,000/year core banking automation contract with an exclusive non-compete clause "
            "preventing AetherCore from onboarding rival tier-1 banks in the region until December 2027."
        ),
    },
    {
        "id": 5,
        "category": "Sales & Financial Operations",
        "access": "restricted",
        "text": (
            "RESTRICTED INTERNAL FINANCIALS: "
            "Software platform licensing maintains an 84% gross margin, while custom implementation services average a 38% margin. "
            "Account Executives are authorized to offer up to a 15% list-price discount; Regional Sales Managers can approve "
            "an unpublished floor discount up to 32% ($3,060/month Enterprise tier) to close multi-year deals. "
            "Q4 2026 ARR target is $18.5M with a $420,000 discretionary enterprise deal-desk reserve."
        ),
    },
]

def main():
    ai_client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    qdrant = QdrantClient(
        url=os.environ["QDRANT_URL"],
        api_key=os.environ["QDRANT_API_KEY"],
    )

    texts = [doc["text"] for doc in DOCUMENTS]
    embed_resp = ai_client.models.embed_content(
        model="gemini-embedding-001",
        contents=texts,
    )
    vectors = [emb.values for emb in embed_resp.embeddings]
    vector_size = len(vectors[0])

    if qdrant.collection_exists(COLLECTION_NAME):
        qdrant.delete_collection(COLLECTION_NAME)

    qdrant.create_collection(
        collection_name=COLLECTION_NAME,
        vectors_config=models.VectorParams(
            size=vector_size,
            distance=models.Distance.COSINE,
        ),
    )

    qdrant.create_payload_index(
        collection_name=COLLECTION_NAME,
        field_name="access",
        field_schema=models.PayloadSchemaType.KEYWORD,
    )

    points = [
        models.PointStruct(
            id=doc["id"],
            vector=vectors[idx],
            payload={
                "category": doc["category"],
                "access": doc["access"],
                "text": doc["text"],
            },
        )
        for idx, doc in enumerate(DOCUMENTS)
    ]

    qdrant.upsert(collection_name=COLLECTION_NAME, points=points)
    print(f"Success! Seeded {len(points)} categories (vector_size={vector_size}) into '{COLLECTION_NAME}'.")

if __name__ == "__main__":
    main()
