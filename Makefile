main: lint
		uv run main.py

lint:
		uvx ruff check

format: lint
		uvx ruff format

test:
		uv run test.py
