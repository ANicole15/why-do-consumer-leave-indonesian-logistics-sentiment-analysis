"""Calculate transparent sentiment-validation outputs from human annotations."""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd


LABELS = ["positive", "neutral", "negative"]


def load_table(path: Path) -> pd.DataFrame:
    if path.suffix.lower() in {".xlsx", ".xls"}:
        return pd.read_excel(path)
    return pd.read_csv(path)


def normalise(value: object) -> str:
    return str(value).strip().lower()


def main(args: argparse.Namespace) -> None:
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    df = load_table(Path(args.input))
    required = {args.human_column, args.model_column}
    missing = required - set(df.columns)
    if missing:
        raise KeyError(f"Missing columns: {sorted(missing)}")

    labelled = df[[args.human_column, args.model_column]].dropna().copy()
    labelled.columns = ["human", "model"]
    labelled = labelled.map(normalise)
    unexpected = set(labelled["human"]) | set(labelled["model"])
    unexpected -= set(LABELS)
    if unexpected:
        raise ValueError(f"Unexpected sentiment labels: {sorted(unexpected)}")

    matrix = pd.crosstab(labelled["human"], labelled["model"]).reindex(
        index=LABELS, columns=LABELS, fill_value=0
    )
    matrix["total"] = matrix.sum(axis=1)
    matrix.to_csv(output / "sentiment_confusion_matrix.csv")

    rows = []
    n = len(labelled)
    for label in LABELS:
        tp = int(((labelled.human == label) & (labelled.model == label)).sum())
        fp = int(((labelled.human != label) & (labelled.model == label)).sum())
        fn = int(((labelled.human == label) & (labelled.model != label)).sum())
        tn = n - tp - fp - fn
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        rows.append({
            "class": label, "tp": tp, "fp": fp, "fn": fn, "tn": tn,
            "precision": precision, "recall": recall, "f1_score": f1,
            "one_vs_rest_accuracy": (tp + tn) / n if n else 0.0,
        })
    metrics = pd.DataFrame(rows)
    metrics.to_csv(output / "sentiment_per_class_metrics.csv", index=False)

    correct = int((labelled.human == labelled.model).sum())
    summary = pd.DataFrame([{
        "n": n,
        "overall_accuracy": correct / n if n else 0.0,
        "direct_error_rate": 1 - (correct / n) if n else 0.0,
        "macro_precision": metrics.precision.mean(),
        "macro_recall": metrics.recall.mean(),
        "macro_f1": metrics.f1_score.mean(),
    }])
    summary.to_csv(output / "sentiment_validation_summary.csv", index=False)
    print(summary.to_string(index=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--human-column", default="human_sentiment")
    parser.add_argument("--model-column", default="model_sentiment")
    main(parser.parse_args())
