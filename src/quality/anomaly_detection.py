import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.metrics import precision_recall_fscore_support


FEATURE_NAMES = [
    "log_absolute_quantity",
    "log_absolute_price",
    "log_absolute_transaction_value",
    "negative_quantity"
]


def make_features(records):
    features = []

    for event in records:
        quantity = float(event["quantity"])
        price = float(event["unit_price"])

        features.append([
            np.log1p(abs(quantity)),
            np.log1p(abs(price)),
            np.log1p(abs(quantity * price)),
            float(quantity < 0)
        ])

    return np.asarray(features, dtype=float)


def modified_z_scores(reference, observations):
    median = np.median(reference, axis=0)

    mad = np.median(
        np.abs(reference - median),
        axis=0
    )

    # Constant features are excluded from MAD scoring.
    active = mad > 1e-12
    scores = np.zeros_like(observations, dtype=float)

    scores[:, active] = (
        0.6745
        * np.abs(
            observations[:, active] - median[active]
        )
        / mad[active]
    )

    return np.max(scores, axis=1)


def fit_detector(training_records, config):
    settings = config["anomaly_detection"]

    features = make_features(training_records)

    model = IsolationForest(
        n_estimators=settings["n_estimators"],
        contamination=settings["contamination"],
        random_state=settings["random_state"],
        n_jobs=1
    )

    model.fit(features)

    return model, features


def score_records(model, reference, records, config):
    features = make_features(records)

    predictions = model.predict(features)
    scores = -model.decision_function(features)

    statistical = modified_z_scores(
        reference,
        features
    )

    threshold = config[
        "anomaly_detection"
    ]["modified_z_threshold"]

    results = []

    for index, event in enumerate(records):
        results.append({
            "event_id": event["event_id"],
            "isolation_forest_anomaly": bool(
                predictions[index] == -1
            ),
            "statistical_anomaly": bool(
                statistical[index] > threshold
            ),
            "isolation_score": float(scores[index]),
            "modified_z_score": float(statistical[index])
        })

    return results


def classification_metrics(labels, predictions):
    precision, recall, f1, _ = (
        precision_recall_fscore_support(
            labels,
            predictions,
            average="binary",
            zero_division=0
        )
    )

    labels = np.asarray(labels, dtype=int)
    predictions = np.asarray(predictions, dtype=int)

    return {
        "precision": round(float(precision), 6),
        "recall": round(float(recall), 6),
        "f1_score": round(float(f1), 6),
        "true_positives": int(
            np.sum((labels == 1) & (predictions == 1))
        ),
        "false_positives": int(
            np.sum((labels == 0) & (predictions == 1))
        ),
        "true_negatives": int(
            np.sum((labels == 0) & (predictions == 0))
        ),
        "false_negatives": int(
            np.sum((labels == 1) & (predictions == 0))
        )
    }


def evaluate_synthetic_anomalies(
    model, reference, holdout_records, config
):
    rng = np.random.default_rng(
        config["anomaly_detection"]["random_state"]
    )

    count = min(100, len(holdout_records))

    indices = rng.choice(
        len(holdout_records),
        size=count,
        replace=False
    )

    synthetic = []

    for index, position in enumerate(indices):
        event = dict(holdout_records[int(position)])

        event["event_id"] = f"SYNTHETIC_ANOMALY_{index}"

        event["quantity"] = str(
            max(1, abs(int(event["quantity"]))) * 1000
        )

        event["unit_price"] = str(
            max(1.0, abs(float(event["unit_price"]))) * 100
        )

        synthetic.append(event)

    evaluation = holdout_records + synthetic

    labels = (
        [0] * len(holdout_records)
        + [1] * len(synthetic)
    )

    scored = score_records(
        model, reference, evaluation, config
    )

    ml_predictions = [
        int(row["isolation_forest_anomaly"])
        for row in scored
    ]

    statistical_predictions = [
        int(row["statistical_anomaly"])
        for row in scored
    ]

    return {
        "evaluation_type": "synthetic_holdout_benchmark",
        "reference_records": len(holdout_records),
        "injected_numeric_anomalies": len(synthetic),
        "isolation_forest": classification_metrics(
            labels, ml_predictions
        ),
        "statistical_detector": classification_metrics(
            labels, statistical_predictions
        ),
        "limitation": (
            "Unmodified holdout records are assumed normal. "
            "Synthetic extreme values are not real fraud labels."
        )
    }
