install:
	cd frontend && npm ci && npx playwright install chromium
	cd backend && python3 -m venv .venv && .venv/bin/python -m pip install -r requirements.txt

run:
	./scripts/run.sh

test:
	./scripts/test.sh

demo:
	./scripts/demo.sh

.PHONY: install run test demo
