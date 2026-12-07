# Usisa Data Science Project

Research question: How do temporal patterns and message characteristics differ between spam and other SMS categories in a Philippine SMS collection, and how can these findings help Usisa users recognize potentially suspicious messages?

Application: https://github.com/heliokii/Usisa

Primary dataset: https://www.kaggle.com/datasets/scottleechua/ph-spam-marketing-sms-w-timestamps

## Start here
Open `report/index.html` in your browser. The report runs locally with its accompanying CSS, JavaScript and assets. The proposed explorer is embedded in the report; the separate dashboard refinement was intentionally skipped. The final defense presentation is in `presentation/usisa_final_defense.pptx`. Browser interaction testing remains unverified.

## Organization
- `data/original/`: six original archives, renamed for clarity (original upload numbers 5–10 respectively: PH Spam + Marketing, Tagalog, Philippine Spam, UCI, PhiUSIIL, Malicious URLs). Mendeley was not supplied.
- `data/`: cleaned and engineered datasets and text subsets.
- `data/audit/`: cleaning summary, duplicate and quarantine logs.
- `analysis/`: reproducible preprocessing scripts, feature documentation, EDA scripts/tables/charts and weighted evaluation matrix.
- `report/`: existing HTML/CSS/JS report and proposed explorer.
- `presentation/`: final PowerPoint defense deck and presentation instructions.

## Reproduce analysis from the project root
```sh
python3 -m pip install -r requirements.txt
python3 analysis/clean_data.py data/original/ph-spam-marketing-sms.zip data/reproduced_cleaning
python3 analysis/engineer_features.py data/reproduced_cleaning/cleaned_dataset.csv data/reproduced_features
python3 analysis/eda/eda.py data/reproduced_features/engineered_features.csv analysis/reproduced_eda
```
These commands write to separate directories to preserve existing outputs. The report contains precomputed aggregate data and does not automatically regenerate when the CSVs change.

## Privacy and limitations
Do not publish the original or cleaned SMS files or quarantine logs publicly. The feature files contain pseudonymous identifiers. The report uses aggregated statistics. Spam labels are not verified fraud labels, and the collection is not nationally representative. Text redaction is uneven, timezone unspecified, and keyword indicators have not been manually validated. Evaluation scores are researcher-defined; Mendeley was not inspected.
# Data-Science-Final-Project---Usisa
