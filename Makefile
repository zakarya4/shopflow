install:
	pip install -r requirements.txt

run:
	uvicorn app.main:app --reload

test:
	pytest

lint:
	flake8 app/

coverage:
	pytest --cov=app --cov-report=html --cov-report=term-missing