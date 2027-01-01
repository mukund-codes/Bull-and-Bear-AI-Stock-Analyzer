"""ML Analyzer: classifies market conditions with a Random Forest.

Educational tool only. It cannot predict or guarantee future performance.
"""

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    precision_recall_fscore_support,
)

from analysis.indicators import INDICATOR_COLUMNS, calculate_indicators

# Settings you can change
HORIZON_DAYS = 5          # how many trading days ahead the label looks
BULLISH_THRESHOLD = 1.0   # future return (%) above this is BULLISH
BEARISH_THRESHOLD = -1.0  # future return (%) below this is BEARISH
TRAIN_FRACTION = 0.8
MIN_ROWS = 100            # minimum usable rows needed to train
RANDOM_STATE = 42

CLASSES = ["BEARISH", "NEUTRAL", "BULLISH"]
FEATURES = list(INDICATOR_COLUMNS)  # indicators only, never future values


def _prepare_training_data(indicator_data):
    """Add the future return and label, keeping only complete rows."""
    missing = [c for c in FEATURES + ["Close"] if c not in indicator_data.columns]
    if missing:
        raise ValueError(f"Missing columns: {', '.join(missing)}")

    data = indicator_data.sort_index().copy()

    # shift(-5) looks into the future. This is used ONLY to create the answer.
    data["future_return"] = (
        data["Close"].shift(-HORIZON_DAYS) / data["Close"] - 1
    ) * 100

    # Drop rows with missing values (early warm-up days and the last 5 days).
    data = data.replace([np.inf, -np.inf], np.nan)
    data = data.dropna(subset=FEATURES + ["future_return"])

    # Label AFTER dropping, so an unknown future is never called NEUTRAL.
    data["label"] = "NEUTRAL"
    data.loc[data["future_return"] > BULLISH_THRESHOLD, "label"] = "BULLISH"
    data.loc[data["future_return"] < BEARISH_THRESHOLD, "label"] = "BEARISH"
    return data


def _split_by_time(data):
    """Older rows for training, newer rows for testing, with no overlap."""
    split = int(len(data) * TRAIN_FRACTION)
    # The last HORIZON_DAYS training labels use prices from the test period,
    # so we leave them out to prevent data leakage.
    train = data.iloc[: split - HORIZON_DAYS]
    test = data.iloc[split:]
    return train, test


def _evaluate(model, train, test):
    """Measure the model on data it has never seen."""
    actual = test["label"]
    predicted = model.predict(test[FEATURES])

    # "macro" gives all three classes equal weight.
    # zero_division=0 avoids errors when a class is absent.
    precision, recall, f1, _ = precision_recall_fscore_support(
        actual, predicted, labels=CLASSES, average="macro", zero_division=0
    )
    matrix = confusion_matrix(actual, predicted, labels=CLASSES)

    # Baseline: always guess the most common class seen in training.
    common_class = train["label"].mode()[0]

    return {
        "accuracy": float(accuracy_score(actual, predicted)),
        "baseline_accuracy": float((actual == common_class).mean()),
        "precision": float(precision),
        "recall": float(recall),
        "f1_score": float(f1),
        "confusion_matrix": pd.DataFrame(
            matrix,
            index=[f"actual {c}" for c in CLASSES],
            columns=[f"pred {c}" for c in CLASSES],
        ),
        "train_samples": len(train),
        "test_samples": len(test),
        "absent_in_test": [c for c in CLASSES if c not in set(actual)],
    }


def train_model(indicator_data):
    """Train and evaluate a Random Forest.

    indicator_data: the DataFrame returned by calculate_indicators().
    Returns (model, metrics). Raises ValueError if training is not possible.
    """
    data = _prepare_training_data(indicator_data)
    if len(data) < MIN_ROWS:
        raise ValueError(
            f"Not enough data: {len(data)} usable rows, need {MIN_ROWS}. "
            "Use a longer period such as 5y."
        )

    train, test = _split_by_time(data)
    missing = [c for c in CLASSES if c not in set(train["label"])]
    if missing:
        raise ValueError(f"Training data has no examples of: {', '.join(missing)}")

    model = RandomForestClassifier(
        n_estimators=200,         # number of decision trees
        max_depth=5,              # shallow trees memorise less
        min_samples_leaf=5,
        class_weight="balanced",  # do not ignore the rarer classes
        random_state=RANDOM_STATE,
    )
    model.fit(train[FEATURES], train["label"])

    model.metrics = _evaluate(model, train, test)  # keep results with the model
    return model, model.metrics


def predict_market_condition(indicator_data, model):
    """Classify the newest day using only its own indicator values."""
    latest = indicator_data.sort_index()[FEATURES].tail(1)
    latest = latest.replace([np.inf, -np.inf], np.nan)

    missing = [name for name in FEATURES if latest[name].isna().any()]
    if latest.empty or missing:
        raise ValueError(f"Latest indicators are incomplete: {', '.join(missing)}")

    probabilities = model.predict_proba(latest)[0]
    scores = {
        name: round(float(p), 3) for name, p in zip(model.classes_, probabilities)
    }
    return {
        "condition": max(scores, key=scores.get),
        "probabilities": scores,
        "date": str(latest.index[-1])[:10],
        "metrics": getattr(model, "metrics", None),
    }


def save_model(model, path):
    """Save a trained model to a .joblib file."""
    joblib.dump(model, path)


def load_model(path):
    """Load a saved model. Only load files you created yourself."""
    return joblib.load(path)


# This part runs only when you test this file directly.
if __name__ == "__main__":
    from stock_data import StockDataError, get_stock_data

    try:
        # 5 years gives the model far more examples than the default 1 year.
        history = get_stock_data("RELIANCE.NS", period="5y")["history"]
        indicators = calculate_indicators(history)
        model, metrics = train_model(indicators)
        result = predict_market_condition(indicators, model)
    except (StockDataError, ValueError) as error:
        print("ERROR:", error)
    else:
        print("EVALUATION (newer, unseen data)")
        print(f"  Training samples: {metrics['train_samples']}")
        print(f"  Testing samples:  {metrics['test_samples']}")
        for name in ("accuracy", "baseline_accuracy", "precision", "recall", "f1_score"):
            print(f"  {name}: {metrics[name]:.3f}")
        if metrics["absent_in_test"]:
            print("  Classes absent in test data:", metrics["absent_in_test"])
        print("\nCONFUSION MATRIX")
        print(metrics["confusion_matrix"].to_string())

        print(f"\nLATEST CONDITION ({result['date']}): {result['condition']}")
        for name, probability in result["probabilities"].items():
            print(f"  {name}: {probability:.1%}")
        print("\nEducational classification only, not financial advice.")