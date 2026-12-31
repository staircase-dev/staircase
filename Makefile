.PHONY: init test test-pandas mypy precommit tox build docs

init:
	uv sync --locked
	uv run pre-commit install

test:
	uv run pytest ./tests

# Test each major version of pandas, without changing the project's environment.
# Pandas 2 does not support Python 3.15.
test-pandas:
	uv run --isolated --python 3.14 --group pandas2 pytest ./tests
	uv run --isolated --group pandas3 pytest ./tests

mypy:
	uv run mypy

precommit:
	uv run pre-commit run --all-files

tox:
	uv run tox

build:
	uv build

# Needs pandoc: https://pandoc.org/installing.html
docs:
	uv run --group docs $(MAKE) -C docs html
