# Meridian
NBFC Sales and Branch Intelligence Platform: 2 agents + 5 predictive models on one shared database.

## Quick start
```
cp .env.example .env
make up          # PostgreSQL (PostGIS) + Redis + backend
make db-init     # create schema
make gen-data    # generate synthetic data (about 25 s)
make load-data   # load it into PostgreSQL
make test
```
Backend docs: http://localhost:8000/docs   Frontend: `cd frontend && npm install && npm run dev`

## Layout
| Folder | Purpose |
| --- | --- |
| `database/` | schema, seeds, load scripts |
| `data/` | synthetic data generator (CSV output is git-ignored) |
| `backend/` | FastAPI: login, roles, audit, business API |
| `agents/` | lead agent, field co-pilot, shared rules engine |
| `models/` | one folder per prediction model |
| `jobs/` | Celery tasks: reminders, nightly scoring |
| `frontend/` | React app: 9 dashboards by role |
| `docs/` | architecture, data dictionary, decisions |

Read `CONTRIBUTING.md` before your first pull request.
