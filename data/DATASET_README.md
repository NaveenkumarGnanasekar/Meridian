# Meridian – Synthetic NBFC Dataset (v0.1)

## Decision
Use **synthetic data first** for development. This pack was generated from the Meridian scaffold's existing `generate_data.py`, with one safety adjustment: phone identifiers are visibly non-dialable tokens (`SYNTHETIC-MOBILE-xxxxxx`) rather than random real-format phone numbers. This preserves duplicate matching while preventing accidental calls to real subscribers.

## Purpose and limitations
This dataset is intended for local database/API integration, dashboard testing, workflow simulation, feature engineering and initial ML pipeline experiments. It is **not real NBFC data**, is not a representative sample of the Indian NBFC market, and cannot establish production model accuracy. Its planted patterns are deliberately learnable. Treat every result as a pipeline demonstration only.

## Dataset profile
- CSV tables: 25
- Total rows across CSVs: 1,893,755
- CSV data size: 127.4 MiB
- Random seed: 2026
- Simulated lead and financial history: 2024-01-01 to 2026-11-30 (legacy customer onboarding begins in 2020)
- Synthetic geography: 260 pincode units across selected cities/states in India.
- Synthetic organisation: 60 branches and 683 employees.

## Table counts
| Table | Rows |
|---|---:|
| appointments | 24,299 |
| branch_monthly_ops | 1,998 |
| branches | 60 |
| campaigns | 264 |
| competitor_rates | 17,000 |
| competitors | 8 |
| copilot_sessions | 2,500 |
| customer_snapshots | 273,628 |
| customers | 30,454 |
| eligibility_rules | 6 |
| employee_skills | 1,538 |
| employees | 683 |
| interactions | 247,457 |
| lead_stage_events | 373,644 |
| leads | 106,114 |
| loan_installments | 751,405 |
| loans | 32,294 |
| offers | 9,976 |
| pincode_stats | 1,300 |
| pincodes | 260 |
| policy_chunks | 30 |
| policy_documents | 6 |
| pricing_grid | 18 |
| products | 6 |
| quotes | 18,807 |

## Use-case coverage
1. Lead qualification/distribution: leads, stage events, interactions, appointments, employees, skills and assignments.
2. Field sales co-pilot: policy documents, policy chunks and co-pilot sessions.
3. Cross-selling: customer snapshots, offers, control-group flags and outcomes.
4. Branch benchmarking: branches, employees and monthly operations.
5. Territory analysis: pincodes, annual pincode statistics and branch coordinates.
6. Customer lifetime value: snapshots, loans, instalments, revenue and servicing costs.
7. Competitor intelligence: competitors, competitor rates, quotes and quote outcomes.

## Important planted patterns
- Lead conversion varies with response time and lead source.
- Digital lead response times differ before and after a simulated agent go-live date.
- A small number of branches have deliberately planted performance anomalies.
- Quote win rates vary with the simulated competitor price gap.
- Cross-sell offers include a control group and planted treatment effects for selected segments.
- Loan write-off likelihood varies with a synthetic latent risk score.

These are generator assumptions, not discoveries about actual NBFC customers or markets.

## Generate again
From the Meridian project root, with `numpy` and `pandas` installed:

```bash
python data/generate_data.py data/synthetic_data
```

This regenerates the CSVs with a fixed seed. The generator writes a `load_data.sql` file whose `\copy` paths are relative to the `data/` directory.

## Load into PostgreSQL
From the Meridian project root:

```bash
psql -d meridian -f database/schema/nbfc_schema.sql
cd data
psql -d meridian -f synthetic_data/load_data.sql
```

Run the load command from `meridian/data` because the `\copy` statements reference `synthetic_data/<table>.csv` relative to the current `psql` client directory. Ensure the target database is empty or reset the schema first; this is not an idempotent seed script.

PostGIS and pgvector are optional in the current schema and are commented out. Enable them separately when those modules are implemented. A live PostgreSQL import was not performed in this environment, so verify constraints and row counts after loading.

## Validation performed
- Generator completed successfully.
- Built-in referential-integrity checks reported zero orphan rows for the tested links: loans→customers, loans→leads, leads→employees, instalments→loans, quotes→leads, offers→loans, snapshots→customers, customers→relationship managers and duplicate-lead references.
- Generator printed diagnostic checks for response-time patterns, conversion, branch anomalies, competitor price gaps, cross-sell treatment/control, risk grades and geographic lead distribution.
- CSV headers were compared with the corresponding tables in the included `nbfc_schema.sql`; all 25 generated table headers matched the table column names.

## Safe-use notes
- `SYNTHETIC-MOBILE-*` values are identifiers, not phone numbers. Do not attempt to call them.
- Email addresses use the reserved `example.com` domain.
- Competitor names, rates and source labels are fictional simulation records, not current market intelligence.
- Eligibility and pricing values are illustrative and are not approved NBFC policy.
- Do not present metrics trained/tested on this data as real-world model performance.
- Before calibrating a generator using authorised real data, obtain data-owner, legal, privacy and compliance approval; assess privacy leakage, statistical fidelity and task utility.

## Recommended next step
Load into a local PostgreSQL development database, verify table row counts and constraints, then build a repeatable data-quality report. For predictive tasks, use time-aware splits and exclude all post-outcome information from features.
