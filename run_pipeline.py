"""Run the documented domain-filter -> aspect -> sentiment sequence."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent


def run(command: list[str]) -> None:
    print("Running:", " ".join(command))
    subprocess.run(command, check=True)


def main(args: argparse.Namespace) -> None:
    output = Path(args.output)
    domain_output = output / "01_domain_filter"
    aspect_output = output / "02_aspect_classification"
    sentiment_output = output / "03_sentiment_analysis"

    run([
        sys.executable, str(ROOT / "src" / "logistics_domain_filter.py"),
        "--input", args.input, "--output", str(domain_output),
        "--text-column", args.text_column, "--id-column", args.id_column,
    ])
    run([
        sys.executable, str(ROOT / "src" / "aspect_classification.py"),
        "--input", str(domain_output / "domain_filter_all_reviews.csv"),
        "--output", str(aspect_output),
        "--text-column", args.text_column, "--id-column", args.id_column,
    ])
    run([
        sys.executable, str(ROOT / "src" / "sentiment_analysis.py"),
        "--input", str(aspect_output / "aspect_classification_target_only.csv"),
        "--output", str(sentiment_output),
        "--text-column", args.text_column, "--id-column", args.id_column,
    ])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="Raw/usable review file accepted by the study.")
    parser.add_argument("--output", default="outputs/run_YYYYMMDD")
    parser.add_argument("--text-column", default="comments")
    parser.add_argument("--id-column", default="review_id")
    main(parser.parse_args())
