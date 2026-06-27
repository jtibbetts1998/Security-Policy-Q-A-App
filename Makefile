.PHONY: setup run test clean

setup:
	python3 -m venv .venv
	. .venv/bin/activate && python -m pip install --upgrade pip && pip install -r requirements.txt
	@test -f .env || cp .env.example .env

run:
	. .venv/bin/activate && uvicorn app.main:app --reload

test:
	. .venv/bin/activate && pytest -q

clean:
	rm -rf .pytest_cache __pycache__ app/__pycache__ tests/__pycache__
