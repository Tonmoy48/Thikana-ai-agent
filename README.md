# Thikana — Dhaka Flats & AI Property Advisor

**Thikana** is a full-stack real estate discovery and AI advisory platform tailored for Dhaka, Bangladesh. Built with **FastAPI**, **PostgreSQL (`pgvector`)**, **Google Gemini**, and the **Model Context Protocol (MCP)**, it pairs a role-protected property and inquiry backend with an AI agent capable of live catalog search, policy retrieval (RAG), and multi-turn property consultation.

---

## Key Features

## System Architecture & DataFlow

```mermaid
flowchart LR
    subgraph Clients["Client Layer"]
        UI["Thikana Web UI<br/>(static/index.html)"]
        MCP["External MCP Clients<br/>(POST /mcp)"]
    end

    subgraph Backend["FastAPI Backend (Docker / Render)"]
        RBAC["Auth & RBAC Guards<br/>(JWT / Customer & Admin)"]
        Services["Modular Services<br/>(flats, inquiries, knowledge)"]
        Chat["ChatService<br/>(AI Agent & Tool Loop)"]
    end

    subgraph AI["AI & Embedding Layer"]
        Gemini["Google Gemini<br/>(gemini-3.5-flash-lite)"]
        Embed["EmbeddingClient<br/>(768-dim Vectors)"]
    end

    subgraph DB["Supabase PostgreSQL + pgvector<br/>Schema: flat-sell-agent"]
        Tables[("users, flats, inquiries<br/>(Async SQLAlchemy)")]
        Vectors[("knowledge_chunks<br/>(pgvector Search)")]
    end

    UI -->|"1. REST API + JWT"| RBAC
    MCP -->|"MCP Protocol"| Services
    RBAC -->|"Role & Owner Check"| Services
    Services <-->|"CRUD / SQL Queries"| Tables

    UI -->|"2. POST /api/v1/chat"| Chat
    Chat <-->|"Prompts & Tool Calls"| Gemini
    Chat -->|"Run Flat/RAG Tools"| Services
    Services -->|"Chunk & Embed Policies"| Embed
    Embed -->|"Store / Cosine Search"| Vectors
```

- **Dhaka Flat Catalog & Multi-Faceted Filtering:** Browse residential apartments for `sale` or `rent` across Dhaka neighborhoods (Gulshan, Banani, Badda, Mirpur, Bashundhara, Khilgaon, etc.) with filtering by keyword, area, listing type, bedrooms, price range, square footage, parking, pet-friendliness, and sorting.
- **Role-Based Access Control (RBAC) & Ownership Guards:**
  - JWT authentication (`OAuth2PasswordBearer`) with `customer` and `admin` roles.
  - **Public:** Browse and search active flat listings.
  - **Customers:** Submit property inquiries (`visit`, `buy`, `rent`, `question`) and view/delete only their own inquiries (IDOR-protected).
  - **Admins:** Create, update, and soft-archive (`DELETE`) flats, ingest/delete RAG knowledge chunks, and view/manage all user inquiries.
- **AI Property Advisor (Gemini + RAG + Tool Calling):**
  - Multi-turn conversational agent (`POST /api/v1/chat`) powered by Gemini with automatic tool execution.
  - Combines live database queries (searching and inspecting flats) with semantic vector search over `pgvector` knowledge documents (booking deposits, cancellation policies, legal checklists).
- **Model Context Protocol (MCP) Server:** Exposes Thikana's property and knowledge capabilities over MCP mounted at `/mcp` for external AI clients and agents.
- **Zero-Build Single-Page Web UI:** Responsive frontend built with Tailwind CSS and Vanilla JS (`static/index.html`) served directly by FastAPI at `/`—eliminating CORS complexity and extra frontend build pipelines.
- **Fast Offline Test Suite:** `pytest` suite utilizing FastAPI `dependency_overrides` and an in-memory `FakeLLM` to verify health checks, `401`/`403` RBAC rules, ownership isolation, and agent tool wiring in seconds with zero API token cost.

---

## Tech Stack

| Layer | Technologies |
| :--- | :--- |
| **Backend & API** | Python 3.12, FastAPI, Pydantic v2, Uvicorn |
| **Database & ORM** | PostgreSQL, `pgvector`, Async SQLAlchemy, Alembic |
| **AI & Agent Protocols** | Google Gemini API (`google-genai`), Custom Tool Calling, MCP (`/mcp`) |
| **Authentication** | JWT (`python-jose` / PyJWT), Passlib / Bcrypt, OAuth2 Password Flow |
| **Frontend** | HTML5, Tailwind CSS v4 (Browser CDN), Vanilla JavaScript |
| **Tooling & Testing** | `uv`, Docker & Docker Compose, `pytest`, `httpx` |

---

## Project Structure

```text
├── app/
│   ├── api/v1/              # Versioned API router aggregation
│   ├── core/                # Config settings, security/JWT, global exception handlers
│   ├── db/                  # Async SQLAlchemy engine, session dependency, base models
│   ├── integrations/llm/    # LLMProvider interface & GeminiProvider implementation
│   ├── mcp/                 # Model Context Protocol (MCP) ASGI server
│   ├── modules/
│   │   ├── chat/            # AI assistant endpoints, prompts, tool definitions & service
│   │   ├── flats/           # Property listings CRUD, filters, pagination & soft-archive
│   │   ├── inquiries/       # Customer/Admin property inquiries with ownership checks
│   │   ├── knowledge/       # pgvector RAG document ingestion & semantic search
│   │   └── users/           # Registration, JWT login, current user & role dependencies
│   └── main.py              # FastAPI app entrypoint, lifespan, health checks & UI mount
├── alembic/                 # Database schema migrations
├── static/
│   └── index.html           # Thikana single-page web interface
├── tests/
│   ├── test_rbac.py         # Auth, 401/403 RBAC & inquiry ownership tests
│   └── test_chat_fake_llm.py# Offline AI chat & tool-calling tests using FakeLLM
├── Dockerfile               # Multi-stage non-root production container
├── docker-compose.yml       # Local FastAPI + PostgreSQL (pgvector) stack
└── pyproject.toml           # Project dependencies & uv lockfile
```

---

## Getting Started

### Prerequisites

- **Docker & Docker Compose** (recommended for one-command startup with `pgvector`), *or* **Python 3.12+** with [`uv`](https://docs.astral.sh/uv/) and a local PostgreSQL instance with the `vector` extension enabled.
- A **Google Gemini API Key** from [Google AI Studio](https://aistudio.google.com/).

### 1. Clone & Configure Environment

```bash
git clone https://github.com/Tonmoy48/thikana-ai-agent.git
cd thikana-ai-agent
```

Create a `.env` file in the project root (copy from `.env.example` if present):

```env
APP_NAME="Thikana"
DATABASE_URL="postgresql+asyncpg://postgres:postgres@db:5432/thikana"
SECRET_KEY="change-this-to-a-strong-random-secret-key"
ALGORITHM="HS256"
ACCESS_TOKEN_EXPIRE_MINUTES=60
GEMINI_API_KEY="your-gemini-api-key"
GEMINI_MODEL="gemini-3.5-flash"
```

### 2. Run with Docker Compose

Build and start the backend and PostgreSQL (`pgvector`) containers:

```bash
docker compose up -d --build
```

Apply Alembic migrations (if not automated in entrypoint):

```bash
docker compose exec backend alembic upgrade head
```

Once running, access:
- **Web UI:** [http://localhost:8002/](http://localhost:8002/)
- **Interactive API Docs (Swagger):** [http://localhost:8002/docs](http://localhost:8002/docs)
- **Health & DB Vector Check:** [http://localhost:8002/health/db](http://localhost:8002/health/db)
- **MCP Endpoint:** `http://localhost:8002/mcp`

### 3. Local Development (without Docker for Backend)

```bash
uv sync
uv run alembic upgrade head
uv run uvicorn app.main:app --reload --port 8000
```

---

## API Overview & Access Control

| Method | Endpoint | Access | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/` | Public | Serve the Thikana single-page web UI |
| `GET` | `/health` | Public | Application liveness check |
| `GET` | `/health/db` | Public | Verify PostgreSQL connection and `pgvector` extension |
| `POST` | `/api/v1/auth/register` | Public | Register a new customer account |
| `POST` | `/api/v1/auth/login` | Public | Authenticate via OAuth2 form and receive JWT bearer token |
| `GET` | `/api/v1/auth/me` | Authenticated | Retrieve current user profile and role |
| `GET` | `/api/v1/flats` | Public | Search, filter, sort, and paginate Dhaka flats |
| `POST` | `/api/v1/flats` | **Admin** | Create a new flat listing |
| `PATCH` | `/api/v1/flats/{slug}` | **Admin** | Update an existing flat listing |
| `DELETE` | `/api/v1/flats/{slug}` | **Admin** | Soft-archive a flat listing (`is_active = False`) |
| `POST` | `/api/v1/inquiries` | Authenticated | Submit a flat inquiry (`visit`, `buy`, `rent`, `question`) |
| `GET` | `/api/v1/inquiries` | Authenticated | List own inquiries (`customer`) or all inquiries (`admin`) |
| `GET` | `/api/v1/inquiries/{id}` | Owner / **Admin** | View a specific inquiry (`403` for non-owners) |
| `DELETE` | `/api/v1/inquiries/{id}` | Owner / **Admin** | Delete a specific inquiry (`403` for non-owners) |
| `POST` | `/api/v1/knowledge/ingest` | **Admin** | Chunk, embed, and store policy documents in `pgvector` |
| `DELETE` | `/api/v1/knowledge/{id}` | **Admin** | Remove a knowledge chunk from the vector store |
| `POST` | `/api/v1/chat` | Public | Multi-turn AI Property Advisor with RAG & flat tools |
| `ALL` | `/mcp` | MCP Client | Model Context Protocol server transport |

---

## Running Tests

The test suite uses FastAPI's `app.dependency_overrides` with in-memory service fakes and `FakeLLM` so all tests run offline in under 5 seconds without touching PostgreSQL or consuming Gemini API quota:

```bash
uv run python -m pytest -v
```

Covered scenarios:
- `/health` endpoint status verification
- `401 Unauthorized` enforcement on protected routes without a JWT
- `403 Forbidden` blocking `customer` users from admin-only `flats` and `knowledge` mutations
- `403 Forbidden` IDOR protection preventing customers from reading/deleting another user's inquiry
- `204 No Content` confirmation for valid owner and admin deletions
- Multi-turn conversation history, system prompt injection, and tool-calling attachment via `FakeLLM`

---

## Deployment (Render / Container Platforms)

Because `app/main.py` serves `static/index.html` directly and `Dockerfile` bundles both `app/` and `static/` into a single multi-stage image running as a non-root user:

1. Provision a managed PostgreSQL database with `pgvector` enabled (e.g., Supabase, Neon, or Render PostgreSQL).
2. Create a **Render Web Service** connected to this repository using the **Docker** runtime.
3. Configure environment variables (`DATABASE_URL`, `SECRET_KEY`, `GEMINI_API_KEY`, `GEMINI_MODEL`) in the Render dashboard.
4. Run `alembic upgrade head` as a pre-deploy command or one-off shell command.

---

## Author

**Tahmid Mahbub Tonmoy** — [GitHub (@Tonmoy48)](https://github.com/Tonmoy48)
