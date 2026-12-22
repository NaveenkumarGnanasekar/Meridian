Each folder has the same three files: `features.py`, `train.py`, `score.py`.
`lead_conversion` is a supporting scorer used inside the lead agent; the five prediction models are
cross_sell, branch_benchmark, territory, lifetime_value and rate_intelligence.
Rules: features are built "as of" a date (no future data); train on earlier periods, test on later; write results to nbfc.predictions with a model_runs row.
