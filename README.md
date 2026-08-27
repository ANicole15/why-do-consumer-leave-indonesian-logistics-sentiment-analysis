# Shopee Logistics Review Analysis

Reproducibility materials for the computational review-analysis stage of the
study, *“Why Do Customers Leave?” Explaining Platform Switching Through
Emotional Frustration: Evidence from Sentiment Analysis and Survey Research.*

## Scope

The repository implements the documented sequence below:

1. Logistics-domain filtering using the study-specific 122-expression domain dictionary.
2. Rule-based multi-label identification of Timeliness, Condition, and Tracking and Tracing using the study-specific target dictionaries (106 expressions total).
3. Review-level three-class sentiment prediction using
   `w11wo/indonesian-roberta-base-sentiment-classifier`.
4. Expansion of multi-aspect reviews into review-aspect records for descriptive
   sentiment distributions.
5. Optional calculation of sentiment-validation metrics from human annotations.

The method predicts sentiment once for each complete review and associates that
prediction with every identified aspect. It is therefore **review-level
sentiment by logistics dimension**, not independent aspect-level sentiment.

## Repository structure

```text
.
├── src/
│   ├── logistics_domain_filter.py
│   ├── aspect_classification.py
│   ├── sentiment_analysis.py
│   └── validation.py
├── data/                         # Local, excluded from Git
├── outputs/                      # Generated locally, excluded from Git
├── results/                      # Non-identifying aggregate study results
│   └── sentiment_validation_summary.md
├── docs/CODE_AVAILABILITY.md
├── docs/PUBLISH_TO_GITHUB.md
├── requirements.txt
└── run_pipeline.py
```

## Installation

```bash
git clone https://github.com/ANicole15/why-do-consumer-leave-indonesian-logistics-sentiment-analysis.git
cd why-do-consumer-leave-indonesian-logistics-sentiment-analysis
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

For Google Colab:

```python
!git clone https://github.com/ANicole15/why-do-consumer-leave-indonesian-logistics-sentiment-analysis.git
%cd why-do-consumer-leave-indonesian-logistics-sentiment-analysis
!pip install -r requirements.txt
```

## Run the workflow

Place an authorised review file in `data/`. The default workflow expects
`review_id` and `comments` columns.

```bash
python run_pipeline.py \
  --input data/reviews_7338.xlsx \
  --output outputs/run_YYYYMMDD
```

The final sentiment outputs are written to
`outputs/run_YYYYMMDD/03_sentiment_analysis/`.

## Reported aggregate results

The repository does not publish raw reviews, review-level predictions, or the
human-annotation workbook. These files may contain platform-derived text and
user identifiers. Non-identifying aggregate results from the manual sentiment
validation and error analysis are reported in
[`results/sentiment_validation_summary.md`](results/sentiment_validation_summary.md).

## Validation

After manually annotating a sample, calculate the sentiment confusion matrix
and per-class metrics as follows:

```bash
python src/validation.py \
  --input data/human_validation.csv \
  --output outputs/validation_YYYYMMDD \
  --human-column human_sentiment \
  --model-column model_sentiment
```

The script reports direct overall accuracy, direct error rate, per-class
precision/recall/F1, and the conventional macro-F1 (mean of class F1 scores).

## Model and method citations

W. Wongso, “indonesian-roberta-base-sentiment-classifier (Revision e402e46),”
Hugging Face, 2023, doi: 10.57967/hf/0644. Available:
https://huggingface.co/w11wo/indonesian-roberta-base-sentiment-classifier

Y. Liu *et al.*, “RoBERTa: A Robustly Optimized BERT Pretraining Approach,”
arXiv:1907.11692, 2019, doi: 10.48550/arXiv.1907.11692.

B. Wilie *et al.*, “IndoNLU: Benchmark and Resources for Evaluating Indonesian
Natural Language Understanding,” in *Proc. 1st AACL-IJCNLP*, 2020, pp. 843-857,
doi: 10.18653/v1/2020.aacl-main.85.

M. Sokolova and G. Lapalme, “A systematic analysis of performance measures for
classification tasks,” *Information Processing & Management*, vol. 45, no. 4,
pp. 427-437, 2009, doi: 10.1016/j.ipm.2009.03.002.

## Data and privacy

Raw reviews, usernames, human annotations, and generated model outputs are not
included in the public repository. This keeps the public release limited to
code, versioned dictionaries, and execution instructions. See
[`data/README.md`](data/README.md) for the local-data requirements.

## Before public release

- Confirm the generative-AI model/version and access date reported in the manuscript.
- Verify the final domain-dictionary count (122) and target-dictionary count (106).
- Do not upload raw reviews, usernames, human annotations, or private survey data.
- Create a GitHub release and record the release tag or commit hash in the manuscript.
