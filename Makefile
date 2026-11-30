export NEXT_TELEMETRY_DISABLED := 1
UV = uv --directory apps/api
NPM = npm --prefix apps/web

.PHONY: setup api web api-check web-check
setup:
	$(UV) sync --locked
	$(NPM) ci --no-audit --no-fund
api:
	$(UV) run --locked uvicorn scopesignal.main:create_app --factory --app-dir src --host 127.0.0.1 --port 8000 --reload
web:
	$(NPM) run dev
api-check:
	$(UV) run --locked ruff check .
	$(UV) run --locked ruff format --check .
	$(UV) run --locked pytest -q
web-check:
	$(NPM) run lint
	$(NPM) run typecheck
	$(NPM) run build

.PHONY: docker-check
docker-check:
	docker compose exec -T api python - < scripts/check-compose.py
