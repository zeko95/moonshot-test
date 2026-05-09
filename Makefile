.PHONY: up test pre-commit

up:
	docker-compose up

test:
	docker-compose run --rm app sh -c "poetry install --no-root --no-interaction && poetry run pytest"

pre-commit:
	poetry run black .
	poetry run isort .
	poetry run flake8
	poetry run pytest
