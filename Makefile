.PHONY: init test test-pandas mypy precommit tox build docs

init:
	uv sync --locked
	uv run pre-commit install

test:
	uv run pytest ./tests

# Test the oldest supported version of pandas and each major version, without changing the
# project's environment.  Pandas 2.0 needs Python 3.11, and pandas 2 does not support 3.15.
test-pandas:
	uv run --isolated --python 3.11 --group pandas2.0 pytest ./tests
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
