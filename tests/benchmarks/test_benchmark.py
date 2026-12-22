"""Benchmark assertions: extraction must match ground truth exactly.

Ground truth in benchmark.py was read by hand from the example SQL files,
so precision/recall of 1.0 is the correct bar here — anything less is a
parser regression (or a fixture change that must update ground truth).
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

_BENCHMARK_PATH = Path(__file__).with_name("benchmark.py")
_spec = importlib.util.spec_from_file_location("benchmark", _BENCHMARK_PATH)
benchmark = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(benchmark)

CATEGORIES = ("tables", "columns", "primary_keys", "foreign_keys",
              "inferred")


@pytest.mark.parametrize("name", sorted(benchmark.GROUND_TRUTH))
def test_benchmark_precision_recall_perfect(name):
    metrics = benchmark.evaluate(name)
    for category in CATEGORIES:
        metric = metrics[category]
        assert metric["precision"] == 1.0, (
            f"{name}/{category} extra: {metric['extra']}")
        assert metric["recall"] == 1.0, (
            f"{name}/{category} missing: {metric['missing']}")
    # No uncertain candidates on the curated examples: inference is either
    # confident or silent.
    assert metrics["uncertain_count"] == 0


def test_benchmark_ground_truth_sizes():
    truth = benchmark.GROUND_TRUTH
    assert len(truth["ecommerce"]["columns"]) == 9
    assert len(truth["ecommerce"]["foreign_keys"]) == 12
    assert len(truth["university"]["columns"]) == 9
    assert len(truth["university"]["foreign_keys"]) == 11
    assert len(truth["inventory"]["columns"]) == 7
    assert len(truth["inventory"]["foreign_keys"]) == 8
    assert len(truth["legacy-database"]["columns"]) == 11
    assert truth["legacy-database"]["foreign_keys"] == set()
    assert len(truth["legacy-database"]["inferred"]) == 5
    total_columns = sum(len(cols) for fixture in truth.values()
                        for cols in fixture["columns"].values())
    assert total_columns == 73 + 63 + 53 + 65


def test_precision_recall_helper():
    assert benchmark.precision_recall(set(), set()) == (1.0, 1.0)
    assert benchmark.precision_recall({"a"}, set()) == (0.0, 0.0)
    assert benchmark.precision_recall(set(), {"a"}) == (0.0, 0.0)
    assert benchmark.precision_recall({"a", "b"}, {"a", "c"}) == (0.5, 0.5)
