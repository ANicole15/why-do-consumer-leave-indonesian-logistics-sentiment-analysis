# Publish this repository to GitHub

1. In GitHub, create a new empty repository named
   `shopee-logistics-review-analysis`. Do not add a README, `.gitignore`, or
   licence on the GitHub website because this local package already contains
   them.
2. Open a terminal in this folder and run:

```bash
git add .
git commit -m "Add reproducibility materials for logistics review analysis"
git branch -M main
git remote add origin https://github.com/YOUR-GITHUB-USERNAME/shopee-logistics-review-analysis.git
git push -u origin main
```

3. Create a GitHub release, for example `v1.0.0`, after confirming that the
   code and dictionaries exactly match the analysis reported in the manuscript.
4. Replace the paper placeholder with the final URL:

```text
https://github.com/YOUR-GITHUB-USERNAME/shopee-logistics-review-analysis
```

5. Before publishing, inspect the **Files changed** page in GitHub. Do not
   publish raw reviews, usernames, survey data, human-annotation files, or
   generated review-level outputs.
