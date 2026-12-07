# GNU Make. On Windows, GNU Make sets OS=Windows_NT.
ifeq ($(OS),Windows_NT)
    VENV_PY := .venv/Scripts/python
else
    VENV_PY := .venv/bin/python
endif

PYTHON ?= python

.PHONY: setup test run eval

setup:
	$(PYTHON) -m venv .venv
	$(VENV_PY) -m pip install --upgrade pip
	$(VENV_PY) -m pip install -r requirements.txt

test:
	$(VENV_PY) -m pytest

run:
	$(VENV_PY) -m src.cli run --input data/inquiries.csv --mode schema --split dev --out outputs/

eval:
	$(VENV_PY) -m src.evaluate
