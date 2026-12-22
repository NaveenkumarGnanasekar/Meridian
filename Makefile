up:        ; docker compose up -d --build
down:      ; docker compose down
db-init:   ; docker compose exec -T db psql -U meridian -d meridian -f /database/schema/nbfc_schema.sql
gen-data:  ; cd data && python generate_data.py
load-data: ; docker compose exec -T -w /data db psql -U meridian -d meridian -f synthetic_data/load_data.sql
test:      ; cd backend && pytest -q
lint:      ; cd backend && ruff check .
