import joblib

from api_abuse_forensics import ModelTrainer


def test_binary_model_training_and_save_load(balanced_dataset_path, tmp_path):
    trainer = ModelTrainer(model_dir=tmp_path / "models", report_dir=tmp_path / "reports", models_to_train=("xgboost",))
    result = trainer.train_binary(balanced_dataset_path)
    assert result.task == "binary"
    assert (tmp_path / "models" / "binary_classifier.pkl").exists()
    bundle = joblib.load(result.model_path)
    assert bundle["task"] == "binary"
    assert bundle["feature_columns"]


def test_multiclass_model_training(balanced_dataset_path, tmp_path):
    trainer = ModelTrainer(model_dir=tmp_path / "models", report_dir=tmp_path / "reports", models_to_train=("xgboost",))
    result = trainer.train_multiclass(balanced_dataset_path)
    assert result.task == "multiclass"
    assert result.weighted_f1 >= 0
    assert (tmp_path / "models" / "multiclass_classifier.pkl").exists()
