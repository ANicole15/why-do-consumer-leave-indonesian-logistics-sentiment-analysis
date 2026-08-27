"""Run review-level sentiment and merge labels to review-aspect records.

The input must be aspect_classification_target_only.csv from the preceding
rule-based multi-label classification stage. The model predicts sentiment once
per unique review, then the prediction is copied to each matched aspect row.
This is review-level sentiment by logistics dimension, not independent
aspect-level sentiment classification.
"""

from __future__ import annotations

import argparse
import ast
from pathlib import Path

import pandas as pd


MODEL_NAME = "w11wo/indonesian-roberta-base-sentiment-classifier"
ASPECT_ORDER = ["Condition", "Timeliness", "Tracking and Tracing"]
LABEL_MAP = {
    "label_0": "negative",
    "label_1": "neutral",
    "label_2": "positive",
    "negative": "negative",
    "neutral": "neutral",
    "positive": "positive",
}


def parse_aspect_list(value: object) -> list[str]:
    if pd.isna(value) or value in ("", "Others", "[]"):
        return []
    if isinstance(value, list):
        return value
    try:
        parsed = ast.literal_eval(str(value))
        if isinstance(parsed, list):
            return [str(item).strip() for item in parsed if str(item).strip()]
    except (ValueError, SyntaxError):
        pass
    return [item.strip() for item in str(value).split(";") if item.strip()]


def normalise_label(label: object) -> str:
    key = str(label).strip().lower()
    if key not in LABEL_MAP:
        raise ValueError(
            f"Unexpected model label {label!r}. Confirm the checkpoint label mapping."
        )
    return LABEL_MAP[key]


def main(args: argparse.Namespace) -> None:
    # These optional dependencies are installed through requirements.txt.
    # Importing them here keeps --help and static inspection available before
    # the research environment has been installed.
    import torch
    from transformers import pipeline

    source = Path(args.input)
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)

    review_aspects = pd.read_csv(source)
    required = {args.id_column, args.text_column, "aspect_list"}
    missing = required - set(review_aspects.columns)
    if missing:
        raise KeyError(f"Missing columns: {sorted(missing)}")

    review_aspects["aspect"] = review_aspects["aspect_list"].apply(parse_aspect_list)
    review_aspects = review_aspects.explode("aspect").dropna(subset=["aspect"]).copy()

    unique_reviews = review_aspects[[args.id_column, args.text_column]].drop_duplicates(
        subset=[args.id_column]
    ).copy()
    unique_reviews[args.text_column] = unique_reviews[args.text_column].fillna("").astype(str)

    device = 0 if torch.cuda.is_available() else -1
    classifier = pipeline(
        "sentiment-analysis",
        model=args.model,
        tokenizer=args.model,
        device=device,
    )
    predictions = classifier(
        unique_reviews[args.text_column].tolist(),
        truncation=True,
        max_length=args.max_length,
        batch_size=args.batch_size,
    )
    unique_reviews["model_sentiment"] = [
        normalise_label(item["label"]) for item in predictions
    ]

    result = review_aspects.merge(
        unique_reviews[[args.id_column, "model_sentiment"]],
        on=args.id_column,
        how="left",
    )
    result.to_csv(output / "reviews_by_aspect_with_sentiment.csv", index=False)
    unique_reviews.to_csv(output / "review_sentiment_predictions.csv", index=False)

    counts = pd.crosstab(result["aspect"], result["model_sentiment"])
    counts = counts.reindex(index=ASPECT_ORDER, columns=["negative", "neutral", "positive"], fill_value=0)
    counts["total_n"] = counts.sum(axis=1)
    counts.to_csv(output / "sentiment_counts_by_aspect.csv")

    percentages = counts[["negative", "neutral", "positive"]].div(
        counts["total_n"].replace(0, pd.NA), axis=0
    ).mul(100).round(2)
    percentages.columns = ["negative_pct", "neutral_pct", "positive_pct"]
    percentages["total_n"] = counts["total_n"]
    percentages.to_csv(output / "sentiment_percentage_by_aspect.csv")

    print(f"Unique reviews analysed: {len(unique_reviews)}")
    print(f"Review-aspect rows: {len(result)}")
    print(f"Outputs written to: {output.resolve()}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="aspect_classification_target_only.csv")
    parser.add_argument("--output", required=True, help="Output directory")
    parser.add_argument("--text-column", default="comments")
    parser.add_argument("--id-column", default="review_id")
    parser.add_argument("--model", default=MODEL_NAME)
    parser.add_argument("--max-length", type=int, default=512)
    parser.add_argument("--batch-size", type=int, default=16)
    main(parser.parse_args())
