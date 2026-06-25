# LOCAL_DEV_SETUP.md

**Zero to "Fiber Outage Day" running on a 16 GB Apple‑Silicon Mac.**

This is the file you open on day one. It assumes a clean macOS install — every command is the real one to type, every gotcha is one that actually happens. Total time from cold machine to a working `/health` endpoint: about 45 minutes the first time, 5 minutes thereafter.

---

## 1. Prerequisites (versions matter)

| Tool | Minimum version | How to check | How to install |
|---|---|---|---|
| macOS | 13 (Ventura) | `sw_vers` | — |
| Homebrew | 4.x | `brew --version` | `/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"` |
| Python | 3.11.x | `python3.11 --version` | `brew install python@3.11` |
| Node | 20.x LTS | `node --version` | `brew install node@20` |
| Git | any recent | `git --version` | comes with Xcode CLT |
| Xcode CLT | — | `xcode-select -p` | `xcode-select --install` |

**Don't use Python 3.12+ yet** — some optimizer/ML dependencies trail. 3.11 is the sweet spot.
**Don't use Node 22** — Vite plugins are still settling. 20 LTS is fine.

---

## 2. Service installs (PostgreSQL, Redis)

The two stateful services. Native installs are lighter than Docker Desktop on 16 GB.

### 2.1 PostgreSQL 16 — Postgres.app (recommended)

Download from `https://postgresapp.com`. Drag to Applications, open it, click **Initialize** for a Postgres 16 instance. Then add `psql` to your PATH:

```bash
echo 'export PATH="/Applications/Postgres.app/Contents/Versions/16/bin:$PATH"' >> ~/.zshrc
source ~/.zshrc
psql --version   # should print psql (PostgreSQL) 16.x
```

Create the database and user:

```bash
psql -d postgres -c "CREATE USER fieldmind WITH PASSWORD 'change-me';"
psql -d postgres -c "CREATE DATABASE fieldmind OWNER fieldmind;"
psql -d postgres -c "GRANT ALL PRIVILEGES ON DATABASE fieldmind TO fieldmind;"
```

Verify:

```bash
psql -U fieldmind -d fieldmind -h localhost -c "SELECT version();"
# enter password 'change-me' when prompted
```

### 2.2 Redis 7 — Homebrew

```bash
brew install redis
brew services start redis
redis-cli ping   # → PONG
```

Redis on macOS via Homebrew runs on `localhost:6379` with no password — fine for local dev. Never expose this port externally.

### 2.3 Optional: ChromaDB

ChromaDB runs **in‑process** by default (you don't need a separate server). The Python package handles it. Only install a separate Chroma server if you specifically want to share an embedding store across multiple backends, which you don't for the POC.

---

## 3. Get the code & set up Python

```bash
cd ~/Projects   # or wherever you keep code
# from the package output:
cp -r /path/to/fieldmind_poc_repo ./fieldmind
cd fieldmind/backend
```

Create the venv and install dependencies:

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

**Apple Silicon gotcha:** `psycopg[binary]` and `numpy/scipy` install as native ARM64 wheels — no extra steps. If you ever see "x86_64" in error messages, you accidentally launched a Rosetta terminal; close it and use a native one.

**MPS for embeddings** (so the Apple GPU does the encoding):

```bash
python -c "import torch; print(torch.backends.mps.is_available())"
# should print True
```

If `False`: you're on an Intel Mac (use CPU; everything still works, embeddings just slower) or your torch is too old (`pip install --upgrade torch`).

---

## 4. Configuration

```bash
cp .env.example .env
```

Edit `.env`:

```
# LLM
LLM_MODE=anthropic                       # use "stub" for the first run, no key needed
ANTHROPIC_API_KEY=sk-ant-...             # paste your key here when ready
LLM_MODEL_REASONING=claude-sonnet-4-6
LLM_MODEL_FAST=claude-haiku-4-5-20251001

# Database (matches what you just created)
DATABASE_URL=postgresql+psycopg://fieldmind:change-me@localhost:5432/fieldmind

# Local services
REDIS_URL=redis://localhost:6379/0

# Behaviour
OPTIMIZER_SEED=42                        # leave this — deterministic demos
TRUCK_ROLL_COST_EUR=230
TZ=UTC
```

**Start in `LLM_MODE=stub`** for the first run — the whole pipeline runs without any API key, returning canned extraction. Switch to `anthropic` once everything else is green.

Get an API key at `https://console.anthropic.com`. Paste it into `.env`. Never commit `.env` (the `.gitignore` already excludes it).

---

## 5. First run — bring everything up

```bash
# from backend/, venv active

# 5.1 verify imports & run the unit tests (no DB needed)
python -m pytest tests/ -q
# → 32 passed

# 5.2 apply migrations (creates tables)
alembic upgrade head

# 5.3 seed the demo world
python -m scripts.seed
# → "Seeded: 50 technicians, 30 sites, 200 work orders, 8 correlated alarms..."

# 5.4 start the API
uvicorn app.main:app --reload --port 8080
```

In a second terminal:

```bash
curl http://localhost:8080/health
# → {"status":"ok"}

open http://localhost:8080/docs
# → Swagger UI with every endpoint
```

That's the backend up. The frontend is a separate `npm run dev` once you build it — see `FRONTEND_BUILD_GUIDE.md`.

---

## 6. Common errors & fixes

| Symptom | Cause | Fix |
|---|---|---|
| `psycopg.OperationalError: could not connect` | Postgres.app not running, or wrong port | Open Postgres.app; verify with `psql -U fieldmind` |
| `redis.exceptions.ConnectionError` | Redis not started | `brew services restart redis`; `redis-cli ping` |
| `alembic.util.exc.CommandError: Can't locate revision` | first time, no migrations table | `alembic stamp head` then `alembic upgrade head` |
| `400` from Anthropic on extraction | assistant prefill (the known Sonnet 4.6 gotcha) | the code already uses tool/structured output; if you customised the prompt, remove any prefill |
| Backend won't start, "missing settings" | `.env` not loaded or key missing | confirm you're in `backend/`; with `LLM_MODE=anthropic` the key must be set |
| `torch.backends.mps.is_available()` returns `False` | Intel Mac or old torch | acceptable (CPU embeddings work) or `pip install --upgrade torch` |
| Weights sum error on startup | someone edited a profile to not sum to 1.0 | this is the safety guard working — fix the weights |
| Seed hangs at "embedding history" | sentence-transformers downloading the model first time | wait once (~90 MB); it's cached after |
| Port 8080 already in use | something else is bound | `lsof -i :8080`; kill it or `uvicorn ... --port 8081` |

---

## 7. Full reset (when you've messed it up)

```bash
# stop everything
pkill -f uvicorn

# drop and recreate the database
psql -d postgres -c "DROP DATABASE fieldmind;"
psql -d postgres -c "CREATE DATABASE fieldmind OWNER fieldmind;"

# flush Redis
redis-cli FLUSHALL

# re-apply migrations and re-seed
cd backend && source .venv/bin/activate
alembic upgrade head
python -m scripts.seed
```

The `OPTIMIZER_SEED` ensures the seed produces the **same** synthetic world every time.

---

## 8. LLM modes — when to use which

| Mode | When | Cost | Quality | Internet? |
|---|---|---|---|---|
| `stub` | first run, CI, working on UI without burning tokens | zero | canned | no |
| `anthropic` | normal development and the client demo | a few cents per demo run | best | yes |
| Ollama (`llama3.1:8b` etc.) | offline demo with no Wi‑Fi | zero | lower than Claude | no |

Switching mode is just an `.env` edit and restart — no code change. For Ollama, set `LLM_MODE=ollama` and `OLLAMA_HOST=http://localhost:11434` (requires the `llm.py` Ollama adapter from `FRONTEND_BUILD_GUIDE.md §11`).

---

## 9. Recommended day‑to‑day shell aliases

Drop into `~/.zshrc`:

```bash
alias fm-up='cd ~/Projects/fieldmind/backend && source .venv/bin/activate'
alias fm-api='uvicorn app.main:app --reload --port 8080'
alias fm-test='python -m pytest tests/ -q'
alias fm-seed='python -m scripts.seed'
alias fm-reset='psql -d postgres -c "DROP DATABASE fieldmind;" && psql -d postgres -c "CREATE DATABASE fieldmind OWNER fieldmind;" && alembic upgrade head && python -m scripts.seed'
```

---

## 10. You're done when

- `/health` returns ok.
- `/docs` opens Swagger.
- `python -m pytest tests/ -q` shows 32 passing.
- `POST /api/v1/work-orders` followed by `/understand` returns a valid Understanding object (in stub mode the values are canned but the shape is correct).

Now proceed to `BUILD_PLAN.md` for the milestone-by-milestone build order.
