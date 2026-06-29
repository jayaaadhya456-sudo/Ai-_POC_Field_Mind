# FieldMind AI — developer shortcuts (mirrors 10-POC §7 quick-start).
PY ?= ./.venv/bin/python
VERTICAL ?= telecom

.PHONY: install seed train run test reset

install:
	python -m venv .venv
	$(PY) -m pip install --upgrade pip
	$(PY) -m pip install -r requirements.txt

seed:
	$(PY) -m app.seed --vertical $(VERTICAL) --reset

train:           ## trains the duration model if scikit-learn is installed (else heuristic)
	$(PY) -m app.seed --vertical $(VERTICAL) --reset

run:
	$(PY) -m uvicorn app.main:app --reload --port 8000

test:
	$(PY) -m tests.smoke_test
