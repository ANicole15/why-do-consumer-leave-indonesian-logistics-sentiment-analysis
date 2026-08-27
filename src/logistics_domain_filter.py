"""First-stage logistics-domain filtering.

This script uses the final 122-expression logistics-domain dictionary from
logistics_domain_dictionary_development.md. It does not assign Timeliness,
Condition, or Tracking and Tracing aspects; that is a later stage.

Labels:
    LOGISTICS
    NON-LOGISTICS
    LOGISTICS-OUTSIDE-TARGET
    AMBIGUOUS
"""

from pathlib import Path
import argparse
import re
import pandas as pd


# -----------------------------
# Configuration
# -----------------------------

INPUT_FILE = Path("reviews_7338.xlsx")  # Change to your actual file.
OUTPUT_DIR = Path("domain_filter_outputs")
TEXT_COLUMN = "comments"                # Change to your actual column.
ID_COLUMN = "review_id"                 # Change if an ID column exists.


# Final 122-expression domain dictionary.
# These are domain-filter expressions, not the three aspect dictionaries.
DOMAIN_KEYWORDS = {
    "delivery_process": [
        "pengiriman", "pengirimannya", "pengiriman barang",
        "pengiriman paket", "pengiriman pesanan", "kirim", "dikirim",
        "mengirim", "mengantarkan", "pengantaran", "antar", "diantar",
        "mengantar", "delivery", "shipment", "shipping",
        "proses pengiriman", "proses kirim", "layanan pengiriman",
        "layanan antar",
    ],
    "parcel_order": [
        "paket", "paketan", "parcel", "pesanan", "order", "orderan",
        "barang dikirim", "barang sampai", "barang diterima",
        "paket dikirim", "paket sampai", "paket datang", "paket diterima",
        "kiriman", "kiriman barang",
    ],
    "courier_provider": [
        "kurir", "kurirnya", "ekspedisi", "perusahaan ekspedisi",
        "jasa ekspedisi", "pihak ekspedisi", "driver", "pengantar",
        "petugas pengiriman", "agen pengiriman", "drop point",
        "kantor ekspedisi",
    ],
    "shipment_tracking": [
        "resi", "nomor resi", "no resi", "kode resi", "nomor pengiriman",
        "tracking", "tracking paket", "tracking pesanan",
        "tracking pengiriman", "lacak", "melacak", "pelacakan", "dilacak",
        "status pengiriman", "status paket", "status pesanan",
        "update status", "update pengiriman", "update resi", "posisi paket",
    ],
    "packaging_handling": [
        "packing", "paking", "pengemasan", "kemasan", "bungkus",
        "pembungkus", "kardus", "kotak", "bubble wrap",
        "plastik pembungkus", "packing kayu", "packing aman", "packing rapi",
        "dibungkus rapi", "handling",
    ],
    "arrival_timing": [
        "sampai", "sampe", "nyampe", "datang", "tiba", "diterima",
        "sudah sampai", "belum sampai", "belum datang", "belum tiba",
        "estimasi pengiriman", "waktu pengiriman", "jadwal pengiriman",
        "tepat waktu", "telat", "terlambat", "pengiriman cepat",
        "pengiriman lama",
    ],
    "address_delivery_event": [
        "alamat pengiriman", "alamat tujuan", "alamat penerima",
        "tujuan pengiriman", "antar ke rumah", "antar ke alamat",
        "dikirim ke alamat", "sampai rumah", "sampai tujuan", "penerima",
        "salah alamat", "salah kirim",
    ],
    "cost_reverse_logistics": [
        "ongkir", "biaya kirim", "tarif kirim", "gratis ongkir",
        "ongkos kirim", "pickup", "pick up", "ambil paket", "retur",
        "pengembalian paket",
    ],
}


# These expressions can be logistics-related, but do not necessarily belong
# to Timeliness, Condition, or Tracking and Tracing.
OUTSIDE_TARGET_PATTERNS = [
    "kurir ramah",
    "kurirnya ramah",
    "kurir sopan",
    "kurirnya sopan",
    "kurir tidak ramah",
    "kurirnya tidak ramah",
    "antar ke rumah",
    "antar ke alamat",
    "alamat pengiriman",
]

# Used only to avoid labelling a review as OUTSIDE-TARGET when it also
# contains a clear target-aspect signal. This does not perform the final
# aspect classification; that remains a separate stage.
TARGET_ASPECT_HINTS = [
    "estimasi pengiriman", "tepat waktu", "telat", "terlambat",
    "belum sampai", "pengiriman cepat", "pengiriman lama",
    "rusak", "pecah", "patah", "retak", "penyok", "packing",
    "kemasan", "pengemasan", "tracking", "lacak", "pelacakan",
    "resi", "status pengiriman", "status paket", "update pengiriman",
]


# These words require logistics context. For example, "sampai" by itself
# should not automatically be classified as logistics.
CONTEXT_DEPENDENT_TERMS = {
    "sampai", "sampe", "nyampe", "datang", "tiba", "diterima",
    "tepat waktu", "telat", "terlambat", "penerima",
}

CONTEXT_TERMS = {
    "paket", "paketan", "parcel", "pesanan", "order", "kiriman",
    "barang", "pengiriman", "kirim", "dikirim", "kurir", "ekspedisi",
    "resi", "delivery", "shipment", "alamat", "pesan",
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
    return re.sub(r"\s+", " ", str(value)).strip()


def pattern_for(term: str):
    return re.compile(
        r"(?<!\w)" + re.escape(term) + r"(?!\w)",
        flags=re.IGNORECASE,
    )


def compile_dictionary(dictionary: dict[str, list[str]]):
    compiled = {}
    for family, terms in dictionary.items():
        compiled[family] = [(term, pattern_for(term)) for term in terms]
    return compiled


def matched_terms(text: str, compiled_dictionary):
    matches = []

    for family, term_patterns in compiled_dictionary.items():
        for term, pattern in term_patterns:
            if pattern.search(text):
                matches.append({
                    "term": term,
                    "family": family,
                })

    return matches


def has_context(text: str) -> bool:
    return any(pattern_for(term).search(text) for term in CONTEXT_TERMS)


def classify_domain(text: str, matches: list[dict]):
    if not text:
        return "NON-LOGISTICS", ""

    matched = [item["term"] for item in matches]
    matched_lower = {term.lower() for term in matched}

    # Check whether only a context-dependent word was matched.
    only_context_terms = matched_lower and matched_lower.issubset(
        {term.lower() for term in CONTEXT_DEPENDENT_TERMS}
    )

    if only_context_terms and not has_context(text):
        return "AMBIGUOUS", "; ".join(matched)

    if not matches:
        return "NON-LOGISTICS", ""

    outside_matches = [
        pattern_for(term).search(text)
        for term in OUTSIDE_TARGET_PATTERNS
    ]

    has_target_hint = any(
        pattern_for(term).search(text)
        for term in TARGET_ASPECT_HINTS
    )

    if any(outside_matches) and not has_target_hint:
        return "LOGISTICS-OUTSIDE-TARGET", "; ".join(matched)

    return "LOGISTICS", "; ".join(matched)


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Input file not found: {INPUT_FILE}. Update INPUT_FILE first."
        )

    df = load_table(INPUT_FILE)

    if TEXT_COLUMN not in df.columns:
        raise KeyError(
            f"Column {TEXT_COLUMN!r} not found. "
            f"Available columns: {list(df.columns)}"
        )

    if ID_COLUMN not in df.columns:
        df[ID_COLUMN] = range(1, len(df) + 1)

    df[TEXT_COLUMN] = df[TEXT_COLUMN].apply(normalize_text)

    compiled = compile_dictionary(DOMAIN_KEYWORDS)

    match_records = df[TEXT_COLUMN].apply(
        lambda text: matched_terms(text, compiled)
    )

    classifications = [
        classify_domain(text, matches)
        for text, matches in zip(df[TEXT_COLUMN], match_records)
    ]

    df["logistics_status"] = [item[0] for item in classifications]
    df["matched_domain_keywords"] = [item[1] for item in classifications]
    df["matched_domain_keyword_count"] = (
        df["matched_domain_keywords"]
        .replace("", pd.NA)
        .str.split("; ")
        .str.len()
        .fillna(0)
        .astype(int)
    )

    df.to_csv(
        OUTPUT_DIR / "domain_filter_all_reviews.csv",
        index=False,
    )

    logistics = df[
        df["logistics_status"].isin([
            "LOGISTICS",
            "LOGISTICS-OUTSIDE-TARGET",
        ])
    ].copy()

    logistics.to_csv(
        OUTPUT_DIR / "logistics_related_reviews.csv",
        index=False,
    )

    summary = (
        df["logistics_status"]
        .value_counts(dropna=False)
        .rename_axis("logistics_status")
        .reset_index(name="frequency")
    )

    summary.to_csv(
        OUTPUT_DIR / "domain_filter_summary.csv",
        index=False,
    )

    print(summary.to_string(index=False))
    print(f"\nSaved outputs to: {OUTPUT_DIR.resolve()}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Apply the versioned logistics-domain dictionary to customer reviews."
    )
    parser.add_argument("--input", default=str(INPUT_FILE), help="CSV, TSV, XLSX, or XLS review file.")
    parser.add_argument("--output", default=str(OUTPUT_DIR), help="Output directory.")
    parser.add_argument("--text-column", default=TEXT_COLUMN, help="Review-text column name.")
    parser.add_argument("--id-column", default=ID_COLUMN, help="Review identifier column name.")
    args = parser.parse_args()
    INPUT_FILE = Path(args.input)
    OUTPUT_DIR = Path(args.output)
    TEXT_COLUMN = args.text_column
    ID_COLUMN = args.id_column
    main()
