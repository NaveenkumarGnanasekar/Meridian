# Meridian dataset v1.1

Replaces v1.0. Same 29-table schema, same 25 cities, same planted patterns. What changed: **pincodes are now real**.

## Real vs synthetic
| Part | v1.0 | v1.1 |
| --- | --- | --- |
| Pincodes (260) | Invented numbers | **Real India Post pincodes**, 10 to 16 urban plus 2 rural per city, each placed in its real district and state |
| Pincode latitude and longitude | Random points near a city centre | **Real coordinates** (average of the post offices in that pincode) |
| District and state names | Generic | **Real** |
| Everything else (leads, customers, loans, repayments, offers, quotes, employees, branch operations, pincode population and income stats, competitor rates, policy text) | Synthetic | Synthetic, regenerated on top of the real pincodes |

Source: India Post pincode directory, as packaged in the MIT-licensed `indiapins` Python package (underlying data is Government of India open data). Pincode centroids are our own average of office coordinates and are accurate to roughly a few kilometres, not street level.

## Still synthetic, and why
- Customer, lead, loan, quote and branch data: private business data, no public source.
- Pincode population, income and business density: no Census file was reachable from the build environment. These are synthetic values tied to city size. Replace with Census 2011 district data when you can download it.
- Competitor rates and product policies: need dated, sourced figures from lenders' own pages. Do not paste unverified numbers.

## Files
- `synthetic_data/` CSVs, `load_data.sql`, `validation_report.txt`
- `MANIFEST.sha256`, `DATASET_VERSION` (1.1)
- `real/pincodes_real.csv` the chosen real pincodes
- `data_tools/` `build_pincodes.py`, `generate_data.py` (v1.1), `verify.py`
- `verification_report.txt` result of 27 checks

## How the team adopts it (one pull request labelled `data-change`)
1. Replace `data/synthetic_data/`, add `data/real/pincodes_real.csv`, `data/DATASET_VERSION`, `data/MANIFEST.sha256`; replace `data/generate_data.py`.
2. Merge, then everyone reloads: `docker compose down -v`, start the database, apply the schema, load the data.
3. Check: `cd data/synthetic_data && sha256sum -c ../MANIFEST.sha256`.
Row IDs and counts differ from v1.0 (for example 30,828 customers), so nobody should mix v1.0 and v1.1 results.
