# Sentiment validation and error-analysis summary

## Purpose and scope

This file reports non-identifying aggregate results from the manual validation
of review-level sentiment predictions. The validation sample contained 300
review-aspect records. The full human-annotation workbook, individual review
text, and review-level predictions are not deposited because they may contain
platform-derived content and user identifiers.

## Human versus model sentiment classification

| Human label / Model label | Positive | Neutral | Negative | Total |
|---|---:|---:|---:|---:|
| Positive | 255 | 0 | 0 | 255 |
| Neutral | 2 | 2 | 0 | 4 |
| Negative | 12 | 1 | 28 | 41 |
| **Total** | **269** | **3** | **28** | **300** |

| Metric | Result |
|---|---:|
| Overall accuracy (285 / 300 correct predictions) | 95.00% |
| Average per-class accuracy | 96.67% |
| Average per-class error rate | 3.33% |
| Micro precision | 95.00% |
| Micro recall | 95.00% |
| Micro F1-score | 95.00% |
| Macro precision | 87.15% |
| Macro recall | 72.76% |
| Macro F1-score | 79.31% |

| Sentiment class | Precision | Recall | F1-score |
|---|---:|---:|---:|
| Positive | 94.80% | 100.00% | 97.33% |
| Neutral | 66.67% | 50.00% | 57.14% |
| Negative | 100.00% | 68.29% | 81.16% |

The small number of human-labelled neutral records (n = 4) should be considered
when interpreting neutral-class metrics.

## Error analysis

Fifteen misclassified records were reviewed manually. Each was assigned one
primary error category. Fine-grained linguistic categories were recorded only
for records classified as an incorrect prediction despite available textual
cues.

| Primary category | Frequency | Percentage |
|---|---:|---:|
| Incorrect prediction despite available textual cues | 6 | 40.00% |
| Incorrect label in the dataset | 0 | 0.00% |
| Lack of textual cues | 3 | 20.00% |
| Ambivalence | 6 | 40.00% |
| Sarcasm | 0 | 0.00% |
| **Total** | **15** | **100.00%** |

| Fine-grained category for incorrect prediction despite available textual cues | Frequency | Percentage |
|---|---:|---:|
| Amplifier | 0 | 0.00% |
| Reducer | 0 | 0.00% |
| Comparative | 0 | 0.00% |
| Contrastive | 6 | 100.00% |
| Idiom | 0 | 0.00% |
| Modality | 0 | 0.00% |
| Negation | 0 | 0.00% |
| Non-standard spelling | 0 | 0.00% |
| New word/expression | 0 | 0.00% |
| World knowledge | 0 | 0.00% |
| **Total** | **6** | **100.00%** |

## Reproduction note

The scripts calculate validation statistics from a locally stored annotation
file containing `human_sentiment` and `model_sentiment` columns. See
`src/validation.py` and the Validation section of the repository README.
