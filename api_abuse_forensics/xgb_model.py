from __future__ import annotations

import numpy as np
from sklearn.base import BaseEstimator, ClassifierMixin
from sklearn.preprocessing import LabelEncoder
from xgboost import XGBClassifier


class XGBoostLabelClassifier(BaseEstimator, ClassifierMixin):
    """XGBoost classifier wrapper that preserves string labels for the public API."""

    def __init__(
        self,
        n_estimators: int = 120,
        max_depth: int = 5,
        learning_rate: float = 0.08,
        subsample: float = 0.9,
        colsample_bytree: float = 0.9,
        reg_lambda: float = 1.0,
        random_state: int = 42,
        n_jobs: int = -1,
    ) -> None:
        self.n_estimators = n_estimators
        self.max_depth = max_depth
        self.learning_rate = learning_rate
        self.subsample = subsample
        self.colsample_bytree = colsample_bytree
        self.reg_lambda = reg_lambda
        self.random_state = random_state
        self.n_jobs = n_jobs

    def fit(self, X, y):
        self.label_encoder_ = LabelEncoder()
        encoded_y = self.label_encoder_.fit_transform(y)
        self.classes_ = self.label_encoder_.classes_
        objective = "binary:logistic" if len(self.classes_) == 2 else "multi:softprob"
        params = {
            "n_estimators": self.n_estimators,
            "max_depth": self.max_depth,
            "learning_rate": self.learning_rate,
            "subsample": self.subsample,
            "colsample_bytree": self.colsample_bytree,
            "reg_lambda": self.reg_lambda,
            "random_state": self.random_state,
            "n_jobs": self.n_jobs,
            "objective": objective,
            "eval_metric": "logloss" if len(self.classes_) == 2 else "mlogloss",
            "tree_method": "hist",
            "verbosity": 0,
        }
        if len(self.classes_) > 2:
            params["num_class"] = len(self.classes_)
        self.model_ = XGBClassifier(**params)
        self.model_.fit(X, encoded_y)
        return self

    def predict(self, X):
        encoded_predictions = np.asarray(self.model_.predict(X), dtype=int)
        return self.label_encoder_.inverse_transform(encoded_predictions)

    def predict_proba(self, X):
        return self.model_.predict_proba(X)

    @property
    def feature_importances_(self):
        return self.model_.feature_importances_
