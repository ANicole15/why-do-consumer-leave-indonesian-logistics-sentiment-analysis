"""Second-stage classification into the three target logistics aspects.

Input: domain_filter_outputs/domain_filter_all_reviews.csv
Output: aspect_classification_outputs/

This script is multi-label: one review may receive more than one aspect.
It does not run sentiment analysis. Sentiment is the next stage and should
be applied only after the aspect labels have been inspected.
"""

from pathlib import Path
import argparse
import re
import pandas as pd


# -----------------------------
# Configuration
# -----------------------------

INPUT_FILE = Path("domain_filter_outputs/domain_filter_all_reviews.csv")
OUTPUT_DIR = Path("aspect_classification_outputs")
TEXT_COLUMN = "comments"
ID_COLUMN = "review_id"


# Final target-aspect dictionary from the keyword development report:
# 29 Timeliness, 43 Condition, and 34 Tracking and Tracing expressions.
ASPECT_KEYWORDS = {
    "Timeliness": [
        "pengiriman", "pengirimannya", "kirim", "dikirim", "sampai",
        "sampe", "nyampe", "kelamaan", "telat", "terlambat",
        "keterlambatan", "molor", "tepat waktu", "sesuai estimasi",
        "sesuai jadwal", "lewat estimasi", "belum sampai",
        "paket belum sampai", "barang belum sampai", "pengiriman cepat",
        "pengiriman lama", "cepat sampai", "cepet sampai", "lama sampai",
        "sudah sampai", "barang sudah sampai", "pesanan sudah sampai",
        "pengiriman terlambat", "pengiriman belum sampai",
    ],
    "Condition": [
        "order condition", "kondisi", "kondisi baik", "rusak", "kerusakan",
        "pecah", "patah", "retak", "hancur", "penyok", "baret", "lecet",
        "cacat", "bocor", "basah", "kotor", "barang rusak", "barang pecah",
        "barang patah", "barang retak", "barang penyok", "barang cacat",
        "barang lecet", "paket rusak", "paket pecah", "kemasan",
        "kemasan rusak", "bungkus", "packing", "paking", "pengemasan",
        "packing aman", "packing rapi", "dibungkus rapi", "aman sampai",
        "sampai dengan selamat", "dalam kondisi baik",
        "sampai dalam kondisi baik", "ada yang pecah", "ada yang patah",
        "ada yang rusak", "tidak ada yang rusak", "tidak ada yang pecah",
    ],
    "Tracking and Tracing": [
        "tracking", "tracing", "lacak", "melacak", "dilacak", "pelacakan",
        "resi", "nomor resi", "no resi", "kode resi", "cek resi",
        "cek nomor resi", "tracking paket", "tracking pesanan",
        "status pengiriman", "status paket", "status pesanan", "update status",
        "update pengiriman", "update resi", "posisi paket", "keberadaan paket",
        "lokasi paket", "paket tidak bergerak", "status tidak bergerak",
        "status tidak berubah", "status pengiriman tidak berubah",
        "tidak ada update", "belum update", "transit", "gudang",
        "paket di gudang", "resi tidak terlacak", "resi tidak muncul",
    ],
}


# These short terms are retained in the dictionary but require a logistics
# context. This reduces false positives from words such as "sampai" or
# "kondisi" appearing in unrelated text.
CONTEXT_DEPENDENT = {
    "sampai", "sampe", "nyampe", "pengiriman", "kirim", "dikirim",
    "kondisi", "resi", "transit", "gudang", "diterima", "packing",
    "paking", "kemasan", "bungkus", "pengemasan",
}

CONTEXT_TERMS = {
    "paket", "paketan", "parcel", "pesanan", "order", "orderan", "barang",
    "kiriman", "pengiriman", "kirim", "dikirim", "kurir", "ekspedisi",
    "delivery", "shipment", "shipping", "alamat", "penerima", "pesan",
    "nomor resi", "no resi", "tracking", "pelacakan",
}


def load_table(path: Path) -> pd.DataFrame:
    suffix = path.suffix.lower()
    if suffix == ".csv":
        return pd.read_csv(path)
    if suffix == ".tsv":
        return pd.read_csv(path, sep="\t")
    if suffix in {".xlsx", ".xls"}:
        return pd.read_excel(path)
    raise ValueError(f"Unsupported file format: {suffix}")


def normalize_text(value) -> str:
    if pd.isna(value):
        return ""
    return re.sub(r"\s+", " ", str(value)).strip().lower()


def pattern_for(term: str):
    return re.compile(r"(?<!\w)" + re.escape(term) + r"(?!\w)", re.IGNORECASE)


def has_any(text: str, terms: set[str]) -> bool:
    return any(pattern_for(term).search(text) for term in terms)


def is_context_dependent_match(term: str, text: str) -> bool:
    """Return True when a short term has sufficient logistics context."""
    if term not in CONTEXT_DEPENDENT:
        return True
    return has_any(text, CONTEXT_TERMS - {term})


def classify_review(text: str, compiled: dict[str, list[tuple[str, re.Pattern]]]):
    labels = []
    matched_by_aspect = {}

    for aspect, term_patterns in compiled.items():
        matched = []
        for term, pattern in term_patterns:
            if pattern.search(text) and is_context_dependent_match(term, text):
                matched.append(term)
        if matched:
            labels.append(aspect)
            matched_by_aspect[aspect] = matched

    return labels, matched_by_aspect


def compile_dictionary():
    compiled = {}
    for aspect, terms in ASPECT_KEYWORDS.items():
        unique_terms = sorted(
            {normalize_text(term) for term in terms if normalize_text(term)},
            key=len,
            reverse=True,
        )
        compiled[aspect] = [(term, pattern_for(term)) for term in unique_terms]
    return compiled


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Input not found: {INPUT_FILE}. Run logistics_domain_filter.py first "
            "or change INPUT_FILE to the domain-filter output."
        )

    df = load_table(INPUT_FILE)
    required = {TEXT_COLUMN, "logistics_status"}
    missing = required - set(df.columns)
    if missing:
        raise KeyError(f"Missing columns: {sorted(missing)}. Available: {list(df.columns)}")

    if ID_COLUMN not in df.columns:
        df[ID_COLUMN] = range(1, len(df) + 1)

    df[TEXT_COLUMN] = df[TEXT_COLUMN].apply(normalize_text)
    compiled = compile_dictionary()

    # The main analysis uses only clear LOGISTICS rows. Other categories are
    # saved separately so they can be reviewed rather than silently discarded.
    target = df[df["logistics_status"].eq("LOGISTICS")].copy()
    outside_target = df[df["logistics_status"].eq("LOGISTICS-OUTSIDE-TARGET")].copy()
    ambiguous = df[df["logistics_status"].eq("AMBIGUOUS")].copy()

    results = target[TEXT_COLUMN].apply(lambda text: classify_review(text, compiled))
    target["aspect_list"] = results.apply(lambda item: item[0])
    target["aspect_labels"] = target["aspect_list"].apply(
        lambda labels: "; ".join(labels) if labels else "Others"
    )
    target["aspect_count"] = target["aspect_list"].str.len()

    for aspect, column in [
        ("Timeliness", "timeliness"),
        ("Condition", "condition"),
        ("Tracking and Tracing", "tracking_and_tracing"),
    ]:
        target[column] = target["aspect_list"].apply(lambda labels: int(aspect in labels))

    for aspect, column in [
        ("Timeliness", "matched_timeliness_keywords"),
        ("Condition", "matched_condition_keywords"),
        ("Tracking and Tracing", "matched_tracking_keywords"),
    ]:
        target[column] = results.apply(
            lambda item: "; ".join(item[1].get(aspect, []))
        )

    target.to_csv(OUTPUT_DIR / "aspect_classification_all_logistics.csv", index=False)
    target[target["aspect_count"].gt(0)].to_csv(
        OUTPUT_DIR / "aspect_classification_target_only.csv", index=False
    )
    target[target["aspect_count"].eq(0)].to_csv(
        OUTPUT_DIR / "aspect_classification_others.csv", index=False
    )
    outside_target.to_csv(OUTPUT_DIR / "logistics_outside_target.csv", index=False)
    ambiguous.to_csv(OUTPUT_DIR / "logistics_ambiguous_for_review.csv", index=False)

    summary = pd.DataFrame({
        "aspect": ["Timeliness", "Condition", "Tracking and Tracing", "Others"],
        "frequency": [
            int(target["timeliness"].sum()),
            int(target["condition"].sum()),
            int(target["tracking_and_tracing"].sum()),
            int(target["aspect_count"].eq(0).sum()),
        ],
    })
    summary.to_csv(OUTPUT_DIR / "aspect_summary.csv", index=False)

    status_summary = df["logistics_status"].value_counts().rename_axis(
        "logistics_status"
    ).reset_index(name="frequency")
    status_summary.to_csv(OUTPUT_DIR / "domain_status_summary_copy.csv", index=False)

    print(f"Clear LOGISTICS rows classified: {len(target)}")
    print(f"Rows with at least one target aspect: {int(target['aspect_count'].gt(0).sum())}")
    print(f"Rows assigned to Others: {int(target['aspect_count'].eq(0).sum())}")
    print(f"Outside-target rows saved separately: {len(outside_target)}")
    print(f"Ambiguous rows saved for review: {len(ambiguous)}")
    print(f"Outputs written to: {OUTPUT_DIR.resolve()}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Apply versioned multi-label logistics-aspect dictionaries."
    )
    parser.add_argument("--input", default=str(INPUT_FILE), help="Domain-filter output CSV.")
    parser.add_argument("--output", default=str(OUTPUT_DIR), help="Output directory.")
    parser.add_argument("--text-column", default=TEXT_COLUMN, help="Review-text column name.")
    parser.add_argument("--id-column", default=ID_COLUMN, help="Review identifier column name.")
    args = parser.parse_args()
    INPUT_FILE = Path(args.input)
    OUTPUT_DIR = Path(args.output)
    TEXT_COLUMN = args.text_column
    ID_COLUMN = args.id_column
    main()
