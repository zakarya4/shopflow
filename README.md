# ShopFlow

API e-commerce pédagogique construite avec FastAPI, SQLAlchemy, SQLite et Redis.

## Lancer le projet

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload

## Résultats des tests

Tous les tests unitaires passent avec un coverage supérieur à 80 %.

![Résultats des tests](docs/tests_result.png)