---
name: rbac-rag-stack
description: Scaffold a production-ready RAG application with Pre-Retrieval Role-Based Access Control (RBAC) using FastAPI, Qdrant Cloud metadata filtering, Google Gemini API, and Vercel serverless deployment.
---

# Pre-Retrieval RBAC RAG Stack Blueprint

Use this skill when building an AI assistant that must enforce strict permission boundaries between public users and authenticated internal staff/managers.

## Core Architecture Rules
1. **Enforce RBAC at the Vector Query Layer:** Tag every Qdrant point payload with `{"category": str, "access": "public" | "restricted", "text": str}`. Never rely solely on system prompts to hide restricted data.
2. **Pre-Retrieval Filtering:**
   - For unauthenticated/public roles, pass `models.Filter(must=[models.FieldCondition(key="access", match=models.MatchValue(value="public"))])` into `qdrant.query_points()`.
   - For authenticated manager roles, validate `MANAGER_PIN` server-side via `POST /api/verify-pin` and `POST /api/chat` before executing an unfiltered query.
3. **Resilient Model Routing:** Use `gemini-embedding-001` for embeddings and wrap text generation (`gemini-3.5-flash-lite` primary, `gemini-3.8-flash` fallback) with retry handling for `503` capacity spikes.
4. **Vercel Serverless Layout:** Place backend routes in `api/index.py` (`/api/...`) and static frontend assets in `public/index.html` for zero-config edge + serverless deployment. Ensure `requirements.txt` uses UTF-8 without BOM.