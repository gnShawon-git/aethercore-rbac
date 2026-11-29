# AetherCore Systems — RBAC Enterprise RAG Assistant

[![Live Demo](https://img.shields.io/badge/Live_Demo-shawon--prototype.vercel.app-000000?style=for-the-badge&logo=vercel)](https://shawon-prototype.vercel.app/)
[![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Qdrant](https://img.shields.io/badge/Vector_DB-Qdrant_Cloud-DC244C?style=for-the-badge)](https://qdrant.tech/)
[![Gemini API](https://img.shields.io/badge/AI-Google_Gemini-4285F4?style=for-the-badge&logo=google&logoColor=white)](https://ai.google.dev/)

An enterprise Retrieval-Augmented Generation (RAG) assistant engineered with **Pre-Retrieval Role-Based Access Control (RBAC)**. Instead of relying solely on prompt instructions to hide sensitive company records, permission boundaries are enforced directly inside the vector database query layer before any context reaches the LLM.

**Live Application:** [https://shawon-prototype.vercel.app/](https://shawon-prototype.vercel.app/)

---

## Architecture & Security Design

```text
User Query + Role + PIN
        │
        ▼
┌───────────────────────────────┐
│  FastAPI Serverless Backend   │
│  1. Server-side PIN Gate      │
│  2. gemini-embedding-001      │
└───────────────┬───────────────┘
                │
                ▼
┌───────────────────────────────┐
│  Qdrant Cloud Vector Search   │
│  • Customer: access=="public" │
│  • Manager:  unrestricted 5/5 │
└───────────────┬───────────────┘
                │
                ▼
┌───────────────────────────────┐
│  Resilient Gemini Generation  │
│  • Primary: gemini-3.5-flash-lite
│  • Fallback: gemini-3.8-flash │
└───────────────────────────────┘
```

### Key Features
* **Database-Level Pre-Retrieval RBAC:** Knowledge chunks in Qdrant Cloud carry metadata payloads (`category` and `access`). Customer queries apply a strict `models.Filter` (`access == "public"`), guaranteeing zero leakage of restricted financial or contract vectors into the LLM context window.
* **Instant Session State & PIN Authentication:** Dedicated `/api/verify-pin` endpoint validates Manager/Owner credentials in real time, updating the UI between **Public Scope (3/5 Categories)** and **Manager Logged In (5/5 Categories)** with one-click session locking.
* **Resilient Multi-Model Routing:** Automatically retries transient API spikes and falls back from `gemini-3.5-flash-lite` to `gemini-3.8-flash` for high availability.
* **Live Retrieval Audit Trail:** Every assistant response renders color-coded category badges showing the exact permission scope and Qdrant collections queried.

---

## Knowledge Base Access Matrix

| Category | Access Level | Customer Mode | Manager / Owner Mode |
| :--- | :---: | :---: | :---: |
| **Products & Solutions** | `public` | Allowed | Allowed |
| **Support & Service Operations** | `public` | Allowed | Allowed |
| **Projects & Implementations** | `public` | Allowed | Allowed |
| **Sales & Financial Operations** | `restricted` | Blocked | Allowed |
| **Customers & Contracts** | `restricted` | Blocked | Allowed |

---

## Tech Stack

* **Backend:** Python, FastAPI, Pydantic, Uvicorn
* **AI & Embeddings:** Google GenAI SDK (`gemini-embedding-001`, `gemini-3.5-flash-lite`, `gemini-3.8-flash`)
* **Vector Store:** Qdrant Cloud (Cosine similarity with payload indexing)
* **Frontend:** Vanilla HTML5, CSS3, JavaScript (Fetch API, stateful RBAC header)
* **Deployment:** Vercel Serverless Functions (`api/index.py` + static `public/index.html`)

---

## Project Structure

```text
aethercore-rbac/
├── api/
│   └── index.py          # FastAPI endpoints (/api/chat, /api/verify-pin) & Qdrant RBAC logic
├── public/
│   └── index.html        # Interactive split-role chat UI with live audit badges
├── seed.py               # Vector embedding & Qdrant Cloud collection seeding script
├── requirements.txt      # Production Python dependencies
└── .env                  # Local environment secrets (excluded via .gitignore)
```

---

## Local Setup & Run

1. **Clone the repository**
   ```bash
   git clone https://github.com/gnShawon-git/aethercore-rbac.git
   cd aethercore-rbac
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure environment variables**
   Create a `.env` file in the root directory:
   ```env
   GEMINI_API_KEY=your_gemini_api_key
   QDRANT_URL=your_qdrant_cluster_url
   QDRANT_API_KEY=your_qdrant_api_key
   MANAGER_PIN=your_chosen_pin
   ```

4. **Seed Qdrant Cloud & start the server**
   ```bash
   python seed.py
   uvicorn api.index:app --reload --port 8000
   ```
   Open `[http://127.0.0.1:8000](http://127.0.0.1:8000)` in your browser.

---

## Author

**Golam Nobi Shawon**  
* GitHub: [@gnShawon-git](https://github.com/gnShawon-git)
* LinkedIn: [Golam Nobi Shawon](https://www.linkedin.com/in/golam-nobi-shawon/)