"""Tests for tree-based feature_importances extraction in frontend/py/learner.py."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

_LEARNER_PATH = Path(__file__).resolve().parents[1] / "frontend" / "py" / "learner.py"
_SPEC = importlib.util.spec_from_file_location("learner", _LEARNER_PATH)
assert _SPEC and _SPEC.loader
learner = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(learner)


@pytest.mark.parametrize(
    "model_type",
    ["decision_tree", "random_forest", "extra_trees", "gradient_boosting", "adaboost"],
)
def test_regression_tree_models_return_sorted_feature_importances(model_type: str):
    data = learner.load_sample("diabetes")
    features = data["numeric_columns"][:-1]
    target = data["numeric_columns"][-1]

    result = learner.train(model_type, features, target, cv_folds=3, task_type="regression")

    assert "feature_importances" in result
    importances = result["feature_importances"]
    assert len(importances) == len(features)
    assert {item["feature"] for item in importances} == set(features)

    values = [item["importance"] for item in importances]
    assert values == sorted(values, reverse=True)
    assert sum(values) == pytest.approx(1.0, abs=1e-6)

    pred_data = learner.predictions(result["model_id"])
    assert pred_data["feature_importances"] == importances

    model_info = learner.get_model(result["model_id"])
    assert model_info["feature_importances"] == importances


@pytest.mark.parametrize(
    "model_type",
    [
        "decision_tree_clf",
        "random_forest_clf",
        "extra_trees_clf",
        "gradient_boosting_clf",
        "adaboost_clf",
    ],
)
def test_classification_tree_models_return_sorted_feature_importances(model_type: str):
    data = learner.load_sample("iris")
    features = data["numeric_columns"][:-1]
    target = data["numeric_columns"][-1]

    result = learner.train(model_type, features, target, cv_folds=3, task_type="classification")

    assert "feature_importances" in result
    importances = result["feature_importances"]
    assert len(importances) == len(features)
    assert {item["feature"] for item in importances} == set(features)

    values = [item["importance"] for item in importances]
    assert values == sorted(values, reverse=True)
    assert sum(values) == pytest.approx(1.0, abs=1e-6)


@pytest.mark.parametrize(
    ("dataset", "task_type", "model_type"),
    [
        ("diabetes", "regression", "linear_regression"),
        ("diabetes", "regression", "ridge"),
        ("diabetes", "regression", "knn"),
        ("iris", "classification", "logistic_regression"),
        ("iris", "classification", "knn_clf"),
    ],
)
def test_non_tree_models_omit_feature_importances(dataset: str, task_type: str, model_type: str):
    data = learner.load_sample(dataset)
    result = learner.train(
        model_type,
        data["numeric_columns"][:-1],
        data["numeric_columns"][-1],
        cv_folds=3,
        task_type=task_type,
    )

    assert "feature_importances" not in result
    assert "feature_importances" not in learner.predictions(result["model_id"])
    assert "feature_importances" not in learner.get_model(result["model_id"])
