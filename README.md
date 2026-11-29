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
  <a href="https://modelcontextprotocol.io/" target="_blank" rel="noopener noreferrer">
    <img src="https://img.shields.io/badge/Protocol-MCP_Ready-6366F1?style=for-the-badge" alt="MCP Ready" />
  </a>
</p>

An end-to-end Retrieval-Augmented Generation (RAG) enterprise assistant built with **Pre-Retrieval Role-Based Access Control (RBAC)**, packaged as a **live web application**, a **Model Context Protocol (MCP) server**, and a **portable AI coding agent skill**.

Rather than relying on fragile system-prompt instructions to prevent an LLM from revealing confidential data, access permissions are enforced **inside the vector database query layer** before retrieval occurs—guaranteeing that unauthorized records never enter the model's context window.

**Live Production App:** <a href="https://shawon-prototype.vercel.app/" target="_blank" rel="noopener noreferrer">https://shawon-prototype.vercel.app/</a>

## Live Interface Preview

| Customer Mode | Manager Mode |
| :---: | :---: |
| ![Customer mode interface](assets/customer-mode.png) | ![Manager mode interface](assets/manager-mode.png) |
| Public scope · 3/5 categories | PIN-unlocked scope · 5/5 categories |

---

## 1. Business Problem & Architectural Rationale

### Why Prompt-Only Security Fails in Enterprise RAG
In a naive RAG pipeline, all company documents are embedded into a single vector index. If a customer asks *"What is our gross margin or maximum discount floor?"*, semantic search retrieves internal financial documents and passes them into the LLM prompt, relying on a rule like *"Do not share financial data with customers."* That approach is vulnerable to prompt injection, indirect summarization leaks, and accidental disclosure.

### The Pre-Retrieval RBAC Solution
This system separates **authorization** from **generation** across both the web API and the MCP agent tool:
1. **Metadata Tagging at Ingestion (`seed.py`):** Every knowledge chunk is indexed with explicit governance metadata (`category` and `access`: `"public"` vs. `"restricted"`).
2. **Server-Side Authentication Gate (`api/index.py` & `mcp_server.py`):** Requests claiming `manager` privileges are validated against `MANAGER_PIN` before any vector query executes.
3. **Database-Level Filtering (`Qdrant Cloud`):** Customer queries inject a mandatory `models.Filter` (`access == "public"`) directly into `qdrant.query_points()`. Restricted vectors are mathematically excluded from similarity scoring and never leave Qdrant.
4. **Transparent Auditability (`public/index.html`):** Every response returns a retrieval audit trail showing the active permission scope (`3/5` vs. `5/5` categories) and the exact Qdrant categories searched.

---

## 2. System Architecture & Request Lifecycle

```mermaid
flowchart LR
    UI["Web UI + MCP Server"] --> PIN["FastAPI PIN Gate"]
    PIN --> QD["Qdrant Cloud Pre-Retrieval Filter"]

    QD --> PUBLIC["Customer · Public 3/5"]
    QD --> MANAGER["Manager · Full 5/5"]
    PUBLIC --> GEMINI["Gemini Multi-Model Fallback"]
    MANAGER --> GEMINI

    classDef entry fill:#2563eb,color:#ffffff,stroke:#60a5fa,stroke-width:2px
    classDef gate fill:#d97706,color:#ffffff,stroke:#fbbf24,stroke-width:2px
    classDef vector fill:#7c3aed,color:#ffffff,stroke:#a78bfa,stroke-width:2px
    classDef public fill:#059669,color:#ffffff,stroke:#34d399,stroke-width:2px
    classDef manager fill:#dc2626,color:#ffffff,stroke:#f87171,stroke-width:2px
    classDef model fill:#4338ca,color:#ffffff,stroke:#818cf8,stroke-width:2px

    class UI entry
    class PIN gate
    class QD vector
    class PUBLIC public
    class MANAGER manager
    class GEMINI model
```

```mermaid
sequenceDiagram
    actor Customer
    participant UI as Web UI / MCP Client
    participant API as FastAPI PIN Gate
    participant Q as Qdrant Cloud
    actor Manager

    Customer->>UI: Ask restricted question
    UI->>API: POST chat role=customer
    API->>Q: Retrieve with access=public filter
    Q-->>API: 3 public category matches
    API-->>UI: Access-safe response
    UI-->>Customer: Restricted data rejected

    Manager->>UI: Enter PIN and ask restricted question
    UI->>API: POST verify-pin
    API-->>UI: PIN accepted · 5/5 scope
    UI->>API: POST chat role=manager
    API->>Q: Retrieve with no restricted-data filter
    Q-->>API: 5 authorized category matches
    API-->>UI: Grounded executive response
    UI-->>Manager: Full restricted retrieval unlocked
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

## 4. Using the MCP Server (`mcp_server.py`)

This repository includes a **Model Context Protocol (MCP)** server built with `FastMCP`, allowing AI assistants (Claude Desktop, Cursor, Windsurf, VS Code Copilot) to query the RBAC-protected Qdrant knowledge base directly as a native tool.

### Exposed MCP Tool
* **Tool Name:** `query_knowledge_base`
* **Parameters:**
  * `query` *(string, required)*: The natural-language search question.
  * `role` *(string, default: `"customer"`)*: Permission level (`"customer"` or `"manager"`).
  * `pin` *(string, default: `""`)*: Required `MANAGER_PIN` when `role="manager"`.

### Connect to Claude Desktop, Cursor, or VS Code
1. Install dependencies from `requirements.txt` (includes `mcp`):
   ```bash
   pip install -r requirements.txt
   ```
2. Add the following configuration to your MCP client settings file (e.g., `claude_desktop_config.json` or `.cursor/mcp.json`), replacing the path and keys with your own:
   ```json
   {
     "mcpServers": {
       "aethercore-rbac": {
         "command": "python",
         "args": ["/absolute/path/to/aethercore-rbac/mcp_server.py"],
         "env": {
           "GEMINI_API_KEY": "your_gemini_api_key",
           "QDRANT_URL": "your_qdrant_cluster_url",
           "QDRANT_API_KEY": "your_qdrant_api_key",
           "MANAGER_PIN": "your_chosen_pin"
         }
       }
     }
   }
   ```
3. Restart your AI client and test with prompts such as:
   * *"Use `query_knowledge_base` as a customer to check AetherCore's Enterprise SLA response times."*
   * *"Use `query_knowledge_base` with role `manager` and PIN `2026` to check our Enterprise license discount floor."*

---

## 5. Rapid Reuse via Portable Agent Skill (`SKILL.md`)

To let other developers scaffold this exact FastAPI + Qdrant + Gemini Pre-Retrieval RBAC architecture in new projects, the repository packages a portable agent instruction file at `skills/rbac-rag-stack/SKILL.md`.

### Option A: Use with AI Coding Agents (Cursor, Claude Code, Gemini CLI)
Copy `skills/rbac-rag-stack/` into your target workspace's skills/rules directory (for example, `.claude/skills/rbac-rag-stack/` or `.cursor/skills/rbac-rag-stack/`), then prompt your agent:
> *"Use the `rbac-rag-stack` skill to scaffold a Pre-Retrieval RBAC RAG assistant for a healthcare clinic with `patient` (public) and `doctor` (restricted) access roles."*

### Option B: Clone as a GitHub Template
1. Click **Use this template** → **Create a new repository** on <a href="https://github.com/gnShawon-git/aethercore-rbac" target="_blank" rel="noopener noreferrer">github.com/gnShawon-git/aethercore-rbac</a>.
2. Customize the domain chunks in `seed.py`.
3. Run `python seed.py` and import the new repo into Vercel.

---

## 6. REST API Specification

### `POST /api/verify-pin`
Validates Manager credentials upfront without consuming embedding or LLM tokens, enabling immediate UI session state transitions (`Locked` → `Unlocked`).

* **Request Body:**
  ```json
  {
    "pin": "2026"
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
    "pin": "2026"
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

## 7. Repository Structure

```text
aethercore-rbac/
├── api/
│   └── index.py                  # FastAPI endpoints (/api/chat, /api/verify-pin) & Gemini fallback
├── public/
│   └── index.html                # Split-role chat UI, PIN lock/unlock controls & audit badges
├── skills/
│   └── rbac-rag-stack/
│       └── SKILL.md              # Portable AI agent blueprint for scaffolding this stack
├── mcp_server.py                 # FastMCP server exposing query_knowledge_base to AI clients
├── seed.py                       # Qdrant collection initializer & Gemini embedding ingestion script
├── requirements.txt              # Pinned Python dependencies (UTF-8 without BOM)
├── .gitignore                    # Excludes .env, virtual environments, and local IDE artifacts
└── README.md                     # Architecture, MCP/Skill usage guides, and deployment steps
```

---

## 8. Step-by-Step Local Setup & Vercel Deployment

### Prerequisites
* Python 3.10+
* A <a href="https://aistudio.google.com/" target="_blank" rel="noopener noreferrer">Google AI Studio</a> API key (`GEMINI_API_KEY`)
* A free-tier <a href="https://cloud.qdrant.io/" target="_blank" rel="noopener noreferrer">Qdrant Cloud</a> cluster (`QDRANT_URL` and `QDRANT_API_KEY`)

### Step 1: Clone & Install Dependencies
```bash
git clone [https://github.com/gnShawon-git/aethercore-rbac.git](https://github.com/gnShawon-git/aethercore-rbac.git)
cd aethercore-rbac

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

### Step 3: Seed Qdrant Cloud & Start the Web Server
```bash
python seed.py
uvicorn api.index:app --reload --port 8000
```
Open `http://127.0.0.1:8000` in your browser and verify:
1. **Customer Mode Boundary:** In `Customer (Public)` mode, click **Restricted: Margins & Floor** and verify access is denied with only green `[public]` audit tags shown.
2. **Manager Unlock & Lock:** Switch to `Manager / Owner (Restricted)`, enter `MANAGER_PIN`, click **Unlock** (`Manager Logged In (5/5 Categories)`), re-run the restricted prompt, and click **Lock Session** to revert privileges.

### Step 4: Deploy to Vercel
1. Push your repository to GitHub.
2. Import the repository at <a href="https://vercel.com/new" target="_blank" rel="noopener noreferrer">vercel.com/new</a>.
3. Add `GEMINI_API_KEY`, `QDRANT_URL`, `QDRANT_API_KEY`, and `MANAGER_PIN` under **Environment Variables**.
4. Click **Deploy**.

---

## Author

**Golam Nobi Shawon**  
* **Live Demo:** <a href="https://shawon-prototype.vercel.app/" target="_blank" rel="noopener noreferrer">shawon-prototype.vercel.app</a>
* **GitHub:** <a href="https://github.com/gnShawon-git" target="_blank" rel="noopener noreferrer">@gnShawon-git</a>
* **LinkedIn:** <a href="https://www.linkedin.com/in/golam-nobi-shawon/" target="_blank" rel="noopener noreferrer">Golam Nobi Shawon</a>