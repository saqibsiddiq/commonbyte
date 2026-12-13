VENV ?= $(if $(wildcard ../.venv/bin/python),../.venv,.venv)
PY=$(abspath $(VENV))/bin/python
.PHONY: install build start link test smoke seed catalog listen
install:
	python3 -m venv $(VENV)
	$(PY) -m pip install -r backend/requirements.txt
	cd frontend && npm ci
	$(MAKE) build
build:
	cd frontend && npm run build
link:
	@$(PY) -m scripts.local_access
start: link
	$(PY) -m uvicorn backend.main:app --host 127.0.0.1 --port 5173 --no-proxy-headers
test:
	$(PY) -m pytest -q
smoke: build
	$(PY) scripts/smoke.py
seed:
	@$(PY) -m scripts.local_access seed
catalog:
	$(PY) -m scripts.catalog
listen:
	$(PY) -m scripts.stripe_setup --listen
.PHONY: verify-sandbox showcase claim
verify-sandbox:
	$(PY) -m scripts.verify_sandbox
showcase:
	$(PY) -m scripts.showcase_check
claim:
	$(abspath $(VENV))/bin/stripe sandboxes claim --config "$(CURDIR)/data/stripe.toml"

.PHONY: inspect trace browser-install
inspect: build
	$(PY) scripts/smoke.py --inspect
trace:
	$(PY) -m playwright show-trace artifacts/playwright/trace.zip
browser-install:
	$(PY) -m playwright install chromium

.PHONY: hackathon hackathon-listen hackathon-link
HACKATHON = $(PY) -m dotenv -f data/hackathon.env run -- $(PY)
hackathon-listen:
	$(PY) -m scripts.stripe_setup --hackathon --listen
hackathon-link:
	@$(HACKATHON) -m scripts.local_access --hackathon
hackathon: hackathon-link
	CB_STAGE_AI=1 APP_BASE_URL=http://127.0.0.1:5188 $(HACKATHON) -m uvicorn backend.main:app --host 127.0.0.1 --port 5188 --no-proxy-headers --no-access-log

.PHONY: warm-ai
warm-ai:
	$(HACKATHON) -m scripts.warm_ai

.PHONY: preview
preview:
	$(PY) -m scripts.demo_scenarios
	cd frontend && npx --no-install vite build --config preview.config.mjs
	mv frontend/dist/preview/preview.html frontend/dist/preview/index.html
	cp $(firstword $(wildcard demo/CommonByte-Animated.mp4 artifacts/demo/CommonByte-Animated.mp4)) frontend/dist/preview/demo.mp4
	touch frontend/dist/preview/.nojekyll
