.PHONY: dev docker test

dev:
	python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

docker:
	docker compose up --build

test:
	./scripts/check.sh
