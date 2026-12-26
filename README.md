# Meridian

AI-based NBFC sales and branch-distribution platform.

> **Status:** early development. Several modules are still scaffolding.
> **AI outputs are decision support only.** Credit approval, eligibility and pricing stay with authorised staff.

## Capabilities (planned)

Lead qualification and distribution · Field-sales co-pilot · Cross-selling · Branch benchmarking · Territory analysis · Customer lifetime value · Competitor-rate intelligence

## Tech stack

React + TypeScript · FastAPI · PostgreSQL + PostGIS · Redis · Docker Compose

## Project layout

| Folder | Contents |
|---|---|
| `frontend/` | Web app |
| `backend/` | API and tests |
| `agents/` | Lead and co-pilot agents, rules |
| `models/` | ML modules |
| `jobs/` | Background jobs |
| `database/` | Schema and migrations |
| `data/` | Shared synthetic dataset and its generator |
| `docs/` | Architecture, API contracts, data dictionary |

## Meridian_architecture

<img width="3840" height="2160" alt="meridian_architecture" src="https://github.com/user-attachments/assets/9c47564c-a333-4d6f-b6ea-85696187f0be" />


## Quick start

You need Git, Docker with Compose, Python 3.10+ and Node.js (CI uses Python 3.11 and Node 20). Run commands from the project root.

### 1. Clone and configure

```bash
git clone https://github.com/NaveenkumarGnanasekar/Meridian.git
cd Meridian
cp .env.example .env      # PowerShell: Copy-Item .env.example .env
```

In `.env`, set your own database password (in all three places) and a long random `JWT_SECRET`.

### 2. Start the database and Redis

```bash
docker compose up -d db redis
docker compose ps          # wait until both are healthy
```

### 3. Create the schema and load the shared dataset

Run these **once**, on an empty database.

```bash
docker compose exec -T db psql -U meridian -d meridian -v ON_ERROR_STOP=1 -f /database/schema/nbfc_schema.sql
docker compose exec -T -w /data db psql -U meridian -d meridian -v ON_ERROR_STOP=1 -f synthetic_data/load_data.sql
```

Check the load:

```bash
docker compose exec db psql -U meridian -d meridian -c "SELECT COUNT(*) FROM nbfc.customers;"
```

| Table | Expected rows |
|---|---|
| `nbfc.customers` | 30,629 |
| `nbfc.leads` | 106,114 |
| `nbfc.loans` | 32,559 |

### 4. Start the backend

```bash
docker compose up -d --build backend
```

API documentation: http://localhost:8000/docs

### 5. Start the frontend

In a new terminal:

```bash
cd frontend
npm install
npm run dev
```

Open the URL that Vite prints.

## Shared dataset

Everyone uses the dataset committed in `data/synthetic_data/`.

- **Do not** run `data/generate_data.py` (or `make gen-data`) for setup.
- **Do not** edit or replace the CSV files on your own.
- Agree any data change as a team and make it through one Pull Request.

The data is synthetic. Results from it do not show real-world model accuracy. Never commit real customer data.

## Tests and lint

In a new terminal at the project root:

```bash
python3 -m venv .venv      # Windows: py -m venv .venv
source .venv/bin/activate  # PowerShell: .\.venv\Scripts\Activate.ps1
python -m pip install -r backend/requirements.txt
cd backend
python -m pytest -q
ruff check .
```

If globally installed plugins (for example from ROS) break pytest, set `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1`.

## Contributing

Work on a `feat/`, `fix/` or `docs/` branch and open a Pull Request. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Security

- Never commit `.env`, keys or database dumps.
- Authentication is not finished: the app trusts a development role header. Do not deploy it publicly.
