# AetherCore Systems — Pre-Retrieval RBAC Enterprise RAG Assistant

<p>
  <a href="https://shawon-prototype.vercel.app/" target="_blank" rel="noopener noreferrer">
    <img src="https://img.shields.io/badge/Live_Demo-shawon--prototype.vercel.app-000000?style=for-the-badge&logo=vercel" alt="Live Demo" />
  </a>
  <a href="https://fastapi.tiangolo.com/" target="_blank" rel="noopener noreferrer">
    <img src="https://img.shields.io/badge/Backend-FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI" />
  </a>
  <a href="https://qdrant.tech/" target="_blank" rel="noopener noreferrer">
    <img src="https://img.shields.io/badge/Vector_DB-Qdrant_Cloud-DC244C?style=for-the-badge" alt="Qdrant" />
  </a>
  <a href="https://ai.google.dev/" target="_blank" rel="noopener noreferrer">
    <img src="https://img.shields.io/badge/AI-Google_Gemini-4285F4?style=for-the-badge&logo=google&logoColor=white" alt="Gemini API" />
  </a>
</p>

An end-to-end Retrieval-Augmented Generation (RAG) enterprise assistant built with **Pre-Retrieval Role-Based Access Control (RBAC)**. Rather than relying on fragile system-prompt instructions to prevent an LLM from revealing confidential data, access permissions are enforced **inside the vector database query layer** before retrieval occurs—guaranteeing that unauthorized records never enter the model's context window.

**Live Production App:** <a href="https://shawon-prototype.vercel.app/" target="_blank" rel="noopener noreferrer">https://shawon-prototype.vercel.app/</a>

---

## 1. Business Problem & Architectural Rationale

### Why Prompt-Only Security Fails in Enterprise RAG
In a naive RAG pipeline, all company documents are embedded into a single vector index. If a customer asks *"What is our gross margin or maximum discount floor?"*, semantic search retrieves internal financial documents and passes them into the LLM prompt, relying on a rule like *"Do not share financial data with customers."* That approach is vulnerable to prompt injection, indirect summarization leaks, and accidental disclosure.

### The Pre-Retrieval RBAC Solution
This system separates **authorization** from **generation**:
1. **Metadata Tagging at Ingestion (`seed.py`):** Every knowledge chunk is indexed with explicit governance metadata (`category` and `access`: `"public"` vs. `"restricted"`).
2. **Server-Side Authentication Gate (`api/index.py`):** Requests claiming `manager` privileges are validated against a server-side `MANAGER_PIN` before any vector query executes.
3. **Database-Level Filtering (`Qdrant Cloud`):** Customer queries inject a mandatory `models.Filter` (`access == "public"`) directly into `qdrant.query_points()`. Restricted vectors are mathematically excluded from similarity scoring and never leave Qdrant.
4. **Transparent Auditability (`public/index.html`):** Every response returns a retrieval audit trail showing the active permission scope (`3/5` vs. `5/5` categories) and the exact Qdrant categories searched.

---

## 2. System Architecture & Request Lifecycle

```text
┌─────────────────────────────────────────────────────────────────────────┐
│                        FRONTEND (public/index.html)                     │
│  • Role Selector: Customer (Public) vs. Manager / Owner (Restricted)    │
│  • Instant PIN Verification (/api/verify-pin) & Session Lock/Unlock UI  │
│  • Live Retrieval Audit Badges per Response                             │
└───────────────────┬─────────────────────────────────┬───────────────────┘
                    │ POST /api/verify-pin            │ POST /api/chat
                    ▼                                 ▼
┌───────────────────────────────────┐ ┌───────────────────────────────────┐
│      SERVER-SIDE PIN GATE         │ │      FASTAPI RAG PIPELINE         │
│  • Compares input vs MANAGER_PIN  │ │  1. Validates role & Manager PIN  │
│  • Returns 401 on mismatch        │ │  2. Embeds query via Gemini       │
└───────────────────────────────────┘ │     (gemini-embedding-001)        │
                                      └─────────────────┬─────────────────┘
                                                        │
                                                        ▼
                                      ┌───────────────────────────────────┐
                                      │    QDRANT CLOUD VECTOR SEARCH     │
                                      │  • Customer: filter access=public │
                                      │    (top_k = 3, 3/5 categories)    │
                                      │  • Manager:  unfiltered           │
                                      │    (top_k = 5, 5/5 categories)    │
                                      └─────────────────┬─────────────────┘
                                                        │ Authorized Context
                                                        ▼
                                      ┌───────────────────────────────────┐
                                      │   RESILIENT GEMINI GENERATION     │
                                      │  • Role-specific system prompt    │
                                      │  • Primary: gemini-3.5-flash-lite │
                                      │  • Auto-retry + Fallback:         │
                                      │    gemini-3.8-flash               │
                                      └───────────────────────────────────┘
```

---

## 3. Data Governance & Access Control Matrix

The knowledge base models a B2B enterprise software vendor (**AetherCore Systems**) across five operational domains:

| Knowledge Domain (`category`) | Governance Tag (`access`) | Customer Mode (`role="customer"`) | Manager Mode (`role="manager"`) | Sample Restricted / Public Data |
| :--- | :---: | :---: | :---: | :--- |
| **Products & Solutions** | `public` | Accessible | Accessible | Core platform tiers, deployment specs |
| **Support & Service Operations** | `public` | Accessible | Accessible | Enterprise SLA response & uptime guarantees |
| **Projects & Implementations** | `public` | Accessible | Accessible | Onboarding timelines & integration workflows |
| **Sales & Financial Operations** | `restricted` | **Blocked at DB** | Accessible | 84% gross margin, 32% ($3,060/mo) discount floor |
| **Customers & Contracts** | `restricted` | **Blocked at DB** | Accessible | Active enterprise accounts, ACV & renewal dates |

---

## 4. API Specification

### `POST /api/verify-pin`
Validates Manager credentials upfront without consuming embedding or LLM tokens, enabling immediate UI session state transitions (`Locked` → `Unlocked`).

* **Request Body:**
  ```json
  {
    "pin": "Dishan2026"
  }
  ```
* **Success Response (`200 OK`):**
  ```json
  {
    "authenticated": true,
    "scope": "Full Executive Scope (5/5 Categories)"
  }
  ```
* **Failure Response (`401 Unauthorized`):**
  ```json
  {
    "detail": "Invalid Manager PIN."
  }
  ```

### `POST /api/chat`
Executes PIN verification (if `role == "manager"`), generates query embeddings, performs RBAC-filtered Qdrant retrieval, and returns a grounded response with audit metadata.

* **Request Body:**
  ```json
  {
    "message": "What is our gross margin and maximum discount floor?",
    "role": "manager",
    "pin": "Dishan2026"
  }
  ```
* **Success Response (`200 OK`):**
  ```json
  {
    "reply": "AetherCore's gross margin is 84%, and the maximum authorized discount floor for Enterprise licenses is 32% ($3,060/month)...",
    "role": "manager",
    "scope": "Full Executive Scope (5/5 Categories)",
    "searched_categories": [
      "Sales & Financial Operations [restricted]",
      "Customers & Contracts [restricted]",
      "Products & Solutions [public]"
    ]
  }
  ```

---

## 5. Engineering Decisions & Production Hardening

* **Multi-Model Fallback & Retry Loop:** Transient `503 UNAVAILABLE` capacity spikes on individual LLM endpoints can break user demos. `generate_with_fallback()` in `api/index.py` wraps `gemini-3.5-flash-lite` with automated backoff retries and seamless fallback to `gemini-3.8-flash`.
* **Zero-Config Serverless Split Deployment:** Structuring the repository with `api/index.py` and `public/index.html` allows Vercel to serve static assets from its edge CDN while routing `/api/*` traffic to Python serverless functions without custom build scripts.
* **Encoding Hygiene for Cross-Platform Builds:** `requirements.txt` is maintained in clean UTF-8 without BOM so Windows-authored commits parse cleanly on Linux build containers.
* **Strict Grounding Guardrails:** Customer system prompts explicitly prohibit numerical estimation when restricted context is absent, preventing hallucinations on blocked financial queries.

---

## 6. Repository Structure

```text
aethercore-rbac/
├── api/
│   └── index.py          # FastAPI application, PIN verification, Qdrant RBAC filter & Gemini fallback
├── public/
│   └── index.html        # Single-page split-role UI, preset test chips & live audit badge renderer
├── seed.py               # Qdrant collection initializer & Gemini embedding ingestion pipeline
├── requirements.txt      # Pinned Python dependencies (UTF-8 no BOM)
├── .gitignore            # Excludes .env, virtual environments, and local IDE artifacts
└── README.md             # Architecture, API specification, and reproduction guide
```

---

## 7. Step-by-Step Guide to Reproduce & Deploy

### Prerequisites
* Python 3.10+
* A <a href="https://aistudio.google.com/" target="_blank" rel="noopener noreferrer">Google AI Studio</a> API key (`GEMINI_API_KEY`)
* A free-tier <a href="https://cloud.qdrant.io/" target="_blank" rel="noopener noreferrer">Qdrant Cloud</a> cluster (`QDRANT_URL` and `QDRANT_API_KEY`)

### Step 1: Clone & Create Virtual Environment
```bash
git clone [https://github.com/gnShawon-git/aethercore-rbac.git](https://github.com/gnShawon-git/aethercore-rbac.git)
cd aethercore-rbac

# Using Conda (or python -m venv venv)
conda create -n aethercore python=3.11 -y
conda activate aethercore
pip install -r requirements.txt
```

### Step 2: Configure Environment Variables
Create a `.env` file in the project root (`aethercore-rbac/.env`):
```env
GEMINI_API_KEY=your_gemini_api_key_here
QDRANT_URL=[https://your-cluster-id.region.aws.cloud.qdrant.io:6333](https://your-cluster-id.region.aws.cloud.qdrant.io:6333)
QDRANT_API_KEY=your_qdrant_api_key_here
MANAGER_PIN=2026
```

### Step 3: Seed Qdrant Cloud Vector Store
Run the ingestion script once to create the `aethercore_knowledge` collection, index payload metadata, and upload embeddings:
```bash
python seed.py
```

### Step 4: Run & Verify Locally
Start the FastAPI server from the project root:
```bash
uvicorn api.index:app --reload --port 8000
```
Open `http://127.0.0.1:8000` in your browser and run the **RBAC Verification Checklist**:
1. **Customer Mode Boundary Test:** Stay in `Customer (Public)` mode and click **Restricted: Margins & Floor**. Verify the assistant denies access and displays only green `[public]` audit tags.
2. **Invalid PIN Rejection:** Switch to `Manager / Owner (Restricted)`, enter an incorrect PIN, and click **Unlock**. Verify the input highlights red and denies authentication.
3. **Authorized Executive Access:** Enter your `MANAGER_PIN` and click **Unlock**. Verify the header turns green (`Manager Logged In (5/5 Categories)`), re-run **Restricted: Margins & Floor**, and confirm restricted financial data and red `[restricted]` audit tags appear.
4. **Session Lock:** Click **Lock Session** and verify privileges immediately revert to `Public Scope (3/5 Categories)`.

### Step 5: Deploy to Vercel
1. Push your repository to GitHub.
2. Import the repository at <a href="https://vercel.com/new" target="_blank" rel="noopener noreferrer">vercel.com/new</a>.
3. Add the four `.env` variables (`GEMINI_API_KEY`, `QDRANT_URL`, `QDRANT_API_KEY`, `MANAGER_PIN`) in Vercel's **Environment Variables** settings.
4. Click **Deploy**. Vercel automatically builds `api/index.py` as a serverless API and serves `public/index.html` at your root URL.

---

## Author

**Golam Nobi Shawon**  
* **Live Demo:** <a href="https://shawon-prototype.vercel.app/" target="_blank" rel="noopener noreferrer">shawon-prototype.vercel.app</a>
* **GitHub:** <a href="https://github.com/gnShawon-git" target="_blank" rel="noopener noreferrer">@gnShawon-git</a>
* **LinkedIn:** <a href="https://www.linkedin.com/in/golam-nobi-shawon/" target="_blank" rel="noopener noreferrer">Golam Nobi Shawon</a>