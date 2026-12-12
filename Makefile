# FFmpeg/FFprobe are provisioned by `scripts/toolchain.sh` (the pinned 9.1 static build, verified
# against its digest) unless the system already meets the floor. Prepending the provisioned bin
# here keeps every target — and everything those targets spawn — on the same pair.
export PATH := $(CURDIR)/.toolchain/ffmpeg/bin:$(PATH)

toolchain:
	./scripts/toolchain.sh

install: toolchain
	cd frontend && npm ci && npx playwright install chromium
	cd backend && python3 -m venv .venv && .venv/bin/python -m pip install -r requirements.txt

run: toolchain
	./scripts/run.sh

test: toolchain
	./scripts/test.sh

demo: toolchain
	./scripts/demo.sh

characterize: toolchain
	cd frontend && npx playwright test -c playwright.characterization.config.ts

mutation: toolchain
	./scripts/mutation.sh

mutation-backend: toolchain
	./scripts/mutation.sh backend

mutation-frontend: toolchain
	./scripts/mutation.sh frontend

mutation-clean:
	rm -rf backend/mutants frontend/.stryker-tmp

.PHONY: toolchain install run test demo characterize mutation mutation-backend mutation-frontend mutation-clean
