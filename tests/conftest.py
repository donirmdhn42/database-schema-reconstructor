"""Shared path helpers and fixtures for the test suite."""

from __future__ import annotations

from pathlib import Path

import pytest

from schema_reconstructor.parsers import load_source

ROOT = Path(__file__).resolve().parent.parent
EXAMPLES_DIR = ROOT / "examples"
FIXTURES_DIR = ROOT / "tests" / "fixtures"

EXAMPLE_NAMES = ("ecommerce", "university", "inventory", "legacy-database")


def example_sql(name: str) -> Path:
    return EXAMPLES_DIR / name / "schema.sql"


def fixture_sql(*parts: str) -> Path:
    return FIXTURES_DIR.joinpath(*parts)


@pytest.fixture(scope="session")
def root() -> Path:
    return ROOT


@pytest.fixture(scope="session")
def examples_dir() -> Path:
    return EXAMPLES_DIR


@pytest.fixture(scope="session")
def fixtures_dir() -> Path:
    return FIXTURES_DIR


@pytest.fixture()
def load_example():
    """Factory: load_example('ecommerce') -> DatabaseSchema (fresh parse)."""

    def _load(name: str):
        return load_source(str(example_sql(name)))

    return _load
