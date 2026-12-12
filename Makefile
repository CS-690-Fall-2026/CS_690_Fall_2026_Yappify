install:
	cd frontend && npm ci && npx playwright install chromium
	cd backend && python3 -m venv .venv && .venv/bin/python -m pip install -r requirements.txt

run:
	./scripts/run.sh

test:
	./scripts/test.sh

demo:
	./scripts/demo.sh

characterize:
	cd frontend && npx playwright test -c playwright.characterization.config.ts

mutation:
	./scripts/mutation.sh

mutation-backend:
	./scripts/mutation.sh backend

mutation-frontend:
	./scripts/mutation.sh frontend

mutation-clean:
	rm -rf backend/mutants frontend/.stryker-tmp

.PHONY: install run test demo characterize mutation mutation-backend mutation-frontend mutation-clean
