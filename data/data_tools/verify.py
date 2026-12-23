import sys, re, numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score
D = sys.argv[1]
r = lambda t, **k: pd.read_csv(f"{D}/{t}.csv", **k)
res = []
def chk(name, ok, detail=''): res.append((name, bool(ok), detail))
pc = r('pincodes', dtype={'pincode': str}); br = r('branches', dtype={'pincode': str}); cu = r('customers', dtype={'pincode': str})
le = r('leads', dtype={'pincode': str}, parse_dates=['created_at']); lo = r('loans', parse_dates=['disbursed_on']); ins = r('loan_installments', parse_dates=['due_date', 'paid_on'])
ev = r('lead_stage_events', parse_dates=['occurred_at']); q = r('quotes'); pr = r('products'); off = r('offers', parse_dates=['offered_on']); sn = r('customer_snapshots', parse_dates=['snapshot_month', 'last_contact_on'])
# B pincodes are real
import os, bz2, json, importlib.util
if os.path.exists('/tmp/pins.pkl'): d = pd.read_pickle('/tmp/pins.pkl')
else:  # needs: pip install indiapins
    root = os.path.dirname(importlib.util.find_spec('indiapins').origin)
    d = pd.DataFrame([json.loads(l) for l in bz2.open(os.path.join(root, 'pins.json.bz2'), 'rt') if l.strip()])
d['Pincode'] = d.Pincode.astype(str).str.zfill(6)
st = d.groupby('Pincode').State.agg(lambda s: s.dropna().mode().iat[0] if s.notna().any() else '').str.title()
m = pc.merge(st.rename('dir_state'), left_on='pincode', right_index=True, how='left')
chk('all 260 pincodes exist in the India Post directory', m.dir_state.notna().all(), f"{m.dir_state.notna().sum()}/260")
chk('pincode state matches the directory', (m.state == m.dir_state).all(), f"{(m.state == m.dir_state).sum()}/260")
chk('coordinates inside India bounds', pc.lat.between(6, 37.5).all() and pc.lon.between(68, 98).all())
chk('pincodes unique, 6 digits', pc.pincode.is_unique and pc.pincode.str.fullmatch(r'\d{6}').all())
for t, df_, c in [('branches', br, 'pincode'), ('customers', cu, 'pincode'), ('leads', le, 'pincode')]:
    chk(f'{t}.pincode all in pincodes table', df_[c].dropna().isin(pc.pincode).all())
# D distances customer -> home branch
hav = lambda a, b, c, e: 12742 * np.arcsin(np.sqrt(np.sin(np.radians(c - a) / 2) ** 2 + np.cos(np.radians(a)) * np.cos(np.radians(c)) * np.sin(np.radians(e - b) / 2) ** 2))
bb = br.set_index('branch_id')
cc = cu.merge(pc[['pincode', 'lat', 'lon']], on='pincode')
dist = hav(cc.lat.values, cc.lon.values, bb.loc[cc.home_branch_id, 'lat'].values, bb.loc[cc.home_branch_id, 'lon'].values)
chk('customers are served by a branch within 150 km (99%)', (dist <= 150).mean() >= .99, f"median {np.median(dist):.1f} km, p90 {np.percentile(dist, 90):.1f} km, max {dist.max():.0f} km")
# E dates and order
chk('leads created 2024-01-01 .. 2026-09-30', le.created_at.min() >= pd.Timestamp('2024-01-01') and le.created_at.max() < pd.Timestamp('2026-10-01'))
chk('loans disbursed on or before 2026-11-30', lo.disbursed_on.max() <= pd.Timestamp('2026-11-30'))
pi = ins.dropna(subset=['paid_on']); chk('no installment paid before its due date', (pi.paid_on >= pi.due_date).all())
chk('no payment dated after data end', ins.paid_on.max() <= pd.Timestamp('2026-11-30'))
order = ['new', 'contacted', 'qualified', 'appointment_set', 'visited', 'sanctioned', 'disbursed']
e = ev[ev.stage.isin(order)].copy(); e['k'] = e.stage.map({s: i for i, s in enumerate(order)}); e = e.sort_values(['lead_id', 'k'])
mono = e.groupby('lead_id').occurred_at.apply(lambda s: s.is_monotonic_increasing)
chk('stage timestamps never go backwards within a lead', mono.all(), f"{(~mono).sum()} leads out of order")
# F values
pm = pr.set_index('product_id'); lm = lo.join(pm[['min_amount', 'max_amount', 'min_tenure_m', 'max_tenure_m']], on='product_id')
chk('loan rates between 8% and 30%', lo.interest_rate.between(8, 30).all(), f"{lo.interest_rate.min()}-{lo.interest_rate.max()}")
chk('loan amounts within product limits', ((lm.sanctioned_amount >= lm.min_amount) & (lm.sanctioned_amount <= lm.max_amount)).all())
chk('loan tenures within product limits', ((lm.tenure_months >= lm.min_tenure_m) & (lm.tenure_months <= lm.max_tenure_m)).all())
age = cu.onboarded_on.str[:4].astype(int) - cu.birth_year; chk('customer age 21-65 at onboarding', age.between(21, 65).all(), f"{age.min()}-{age.max()}")
chk('mobiles are 10 digits starting 6-9', cu.mobile.astype(str).str.fullmatch(r'[6-9]\d{9}').all() and le.mobile.astype(str).str.fullmatch(r'[6-9]\d{9}').all())
chk('customer ids unique; no negative money', cu.customer_id.is_unique and (lo.sanctioned_amount > 0).all() and (ins.due_amount > 0).all())
# H consistency
won = le[le.status == 'disbursed']; chk('every disbursed lead has exactly one loan and vice versa', set(won.lead_id) == set(lo.lead_id.dropna().astype(int)) and lo.lead_id.dropna().is_unique)
chk('won quotes have a loan; lost quotes do not', ((q.outcome == 'won') == q.loan_id.notna()).all())
chk('duplicate leads point to an earlier lead', (le[le.status == 'duplicate'].duplicate_of < le[le.status == 'duplicate'].lead_id).all())
# G nulls
key = {'leads': ['lead_id', 'created_at', 'source', 'status'], 'loans': ['loan_id', 'customer_id', 'product_id', 'disbursed_on'], 'customers': ['customer_id', 'pincode', 'monthly_income']}
for t, cols in key.items():
    chk(f'no nulls in key columns of {t}', not r(t)[cols].isna().any().any())
# I model readiness
iv = r('interactions', parse_dates=['occurred_at']); fr = iv[iv.direction == 'outbound'].groupby('lead_id').occurred_at.min()
x = le[le.status != 'duplicate'].copy(); x['fr_min'] = (x.lead_id.map(fr) - x.created_at).dt.total_seconds() / 60
x = x.merge(pc[['pincode', 'city_tier']], on='pincode', how='left'); x['hour'] = x.created_at.dt.hour; x['dow'] = x.created_at.dt.dayofweek
x['y'] = (x.status == 'disbursed').astype(int)
cats = ['source', 'product_interest', 'income_band', 'employment_type']; num = ['requested_amount', 'consent_to_contact', 'city_tier', 'hour', 'dow']
def prep(df, cols):
    z = df[cols].copy()
    for c in cats:
        if c in cols: z[c] = z[c].astype('category')
    return z
cut = pd.Timestamp('2025-10-01'); tr, te = x[x.created_at < cut], x[x.created_at >= cut]
base_rate = tr.groupby('source').y.mean(); b_auc = roc_auc_score(te.y, te.source.map(base_rate).fillna(tr.y.mean()))
out = {}
for name, cols in [('creation-time features', cats + num), ('+ first-response time', cats + num + ['fr_min'])]:
    mdl = HistGradientBoostingClassifier(max_iter=200, learning_rate=.08, categorical_features='from_dtype', random_state=0).fit(prep(tr, cols), tr.y)
    p = mdl.predict_proba(prep(te, cols))[:, 1]; top = te.y.values[np.argsort(-p)[:len(p) // 10]].mean()
    out[name] = (roc_auc_score(te.y, p), top / te.y.mean())
chk('lead conversion beats the source-only baseline on later months', max(v[0] for v in out.values()) > b_auc + .02 and max(v[0] for v in out.values()) < .95,
    f"baseline AUC {b_auc:.3f}; " + '; '.join(f"{k}: AUC {v[0]:.3f}, top-10% lift {v[1]:.1f}x" for k, v in out.items()))
o = off.merge(sn, left_on=['customer_id', 'offered_on'], right_on=['customer_id', 'snapshot_month'], how='inner').merge(cu[['customer_id', 'monthly_income', 'employment_type']], on='customer_id')
o = o[~o.is_control].copy(); o['y'] = (o.outcome == 'accepted').astype(int); o['days_since_contact'] = (o.offered_on - o.last_contact_on).dt.days
cols = ['product_id', 'products_held', 'active_loans', 'outstanding', 'max_dpd_12m', 'pd_12m', 'days_since_contact', 'monthly_income', 'employment_type']
o['employment_type'] = o.employment_type.astype('category'); cut2 = pd.Timestamp('2025-09-30'); a, b = o[o.offered_on <= cut2], o[o.offered_on > cut2]
mdl = HistGradientBoostingClassifier(max_iter=150, learning_rate=.08, categorical_features='from_dtype', random_state=0).fit(a[cols], a.y)
p = mdl.predict_proba(b[cols])[:, 1]; cs_auc = roc_auc_score(b.y, p); cs_base = roc_auc_score(b.y, -b.days_since_contact)
chk('cross-sell propensity is learnable on later offers', cs_auc > .6 and cs_auc < .95, f"AUC {cs_auc:.3f} (recency-only baseline {cs_base:.3f}); {len(a)} train / {len(b)} test offers")
w = max(len(n) for n, _, _ in res)
for n, ok, dtl in res: print(('PASS ' if ok else 'FAIL ') + n.ljust(w) + ('  ' + dtl if dtl else ''))
print(f"\n{sum(o for _, o, _ in res)}/{len(res)} checks passed")
