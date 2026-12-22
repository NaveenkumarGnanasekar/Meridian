"""NBFC synthetic data generator (v0.1). Run: python generate_data.py
Creates one CSV per table in ./synthetic_data plus load_data.sql.
All people, mobiles and pincodes are synthetic. Patterns are PLANTED on purpose
(see README) so models have something to learn. Accuracy on this data proves the
pipeline works, not that it will work on real customers."""
import numpy as np, pandas as pd, json, os, sys, time
from datetime import timedelta
SEED = 2026
rng = np.random.default_rng(SEED)
OUT = sys.argv[1] if len(sys.argv) > 1 else 'synthetic_data'
os.makedirs(OUT, exist_ok=True)
START, END = pd.Timestamp('2024-01-01'), pd.Timestamp('2026-11-30')
LEAD_END, GO_LIVE = pd.Timestamp('2026-09-30'), pd.Timestamp('2025-07-01')  # GO_LIVE = lead agent starts
N_LEGACY, N_BRANCH = 20000, 60
sig = lambda x: 1 / (1 + np.exp(-x))
T = {}
t0 = time.time()

def hav(la1, lo1, la2, lo2):
    p = np.pi / 180
    a = np.sin((la2 - la1) * p / 2) ** 2 + np.cos(la1 * p) * np.cos(la2 * p) * np.sin((lo2 - lo1) * p / 2) ** 2
    return 12742 * np.arcsin(np.sqrt(a))

def rdates(lo, hi, n):
    return lo + pd.to_timedelta(rng.integers(0, (hi - lo).days + 1, n), unit='D')

def month_idx(s):  # months since START
    return ((s.dt.year - 2024) * 12 + s.dt.month - 1).values

# ---------------- geography ----------------
cities = [('Chennai','Tamil Nadu',1,13.08,80.27,14),('Coimbatore','Tamil Nadu',2,11.00,76.96,10),('Erode','Tamil Nadu',3,11.34,77.72,6),
 ('Tiruppur','Tamil Nadu',3,11.11,77.34,6),('Salem','Tamil Nadu',3,11.66,78.15,6),('Madurai','Tamil Nadu',2,9.93,78.12,8),
 ('Bengaluru','Karnataka',1,12.97,77.59,14),('Mysuru','Karnataka',2,12.30,76.64,6),('Hyderabad','Telangana',1,17.39,78.49,12),
 ('Vijayawada','Andhra Pradesh',2,16.51,80.65,6),('Kochi','Kerala',2,9.93,76.27,8),('Mumbai','Maharashtra',1,19.07,72.88,14),
 ('Pune','Maharashtra',1,18.52,73.86,10),('Nagpur','Maharashtra',2,21.15,79.09,6),('Ahmedabad','Gujarat',1,23.02,72.57,10),
 ('Surat','Gujarat',2,21.17,72.83,6),('Jaipur','Rajasthan',2,26.91,75.79,8),('Delhi','Delhi',1,28.61,77.21,14),
 ('Lucknow','Uttar Pradesh',2,26.85,80.95,8),('Kanpur','Uttar Pradesh',3,26.45,80.33,5),('Indore','Madhya Pradesh',2,22.72,75.86,7),
 ('Bhopal','Madhya Pradesh',2,23.26,77.41,5),('Kolkata','West Bengal',1,22.57,88.36,10),('Patna','Bihar',3,25.59,85.14,6),
 ('Bhubaneswar','Odisha',2,20.30,85.82,5)]
pin = []
for ci, (c, s, t, la, lo, n) in enumerate(cities):
    sd = .05 if t == 1 else .035
    for i in range(n):
        pin.append((f"{10+ci}{i+1:04d}", c, s, t, la + rng.normal(0, sd), lo + rng.normal(0, sd)))
    for j in range(2):  # rural pincodes around each city
        pin.append((f"{10+ci}{n+j+1:04d}", c, s, 4, la + rng.normal(0, .25), lo + rng.normal(0, .25)))
pc = pd.DataFrame(pin, columns=['pincode', 'city', 'state', 'city_tier', 'lat', 'lon'])
pc['district'] = pc.city
pc[['lat', 'lon']] = pc[['lat', 'lon']].round(6)
P = len(pc); tier = pc.city_tier.values
T['pincodes'] = pc[['pincode', 'city', 'district', 'state', 'city_tier', 'lat', 'lon']]

inc_idx0 = np.clip(rng.normal(np.select([tier == 1, tier == 2, tier == 3], [62, 52, 42], 30), 10), 5, 95)
biz0 = np.exp(rng.normal(5.2 - .55 * (tier - 1), .5))
pop0 = np.exp(rng.normal(np.where(tier == 4, 9.6, 10.7 - .25 * (tier - 1)), .45))
ps = []
for y in range(2022, 2027):
    k = y - 2022
    ps.append(pd.DataFrame(dict(pincode=pc.pincode, stat_year=y, population=(pop0 * 1.012 ** k).astype(int),
        households=(pop0 * 1.012 ** k / 4).astype(int), income_index=np.round(np.clip(inc_idx0 + .8 * k + rng.normal(0, .5, P), 1, 100), 2),
        business_density=np.round(biz0 * (1 + .03 * k), 2), vehicle_density=np.round(biz0 * .6 * (1 + .05 * k) * np.exp(rng.normal(0, .1, P)), 2))))
T['pincode_stats'] = pd.concat(ps)
demand = (inc_idx0 / 50) * biz0 ** .3 * (pop0 / 40000); demand = demand / demand.mean()

# ---------------- branches & employees ----------------
pw = demand * np.select([tier == 1, tier == 2, tier == 3], [1, .8, .6], .25)
bp = rng.choice(P, N_BRANCH, replace=False, p=pw / pw.sum())
x = rng.random(N_BRANCH)
opened = np.where(x < .62, rdates(pd.Timestamp('2008-01-01'), pd.Timestamp('2017-12-31'), N_BRANCH),
         np.where(x < .85, rdates(pd.Timestamp('2018-01-01'), pd.Timestamp('2023-12-31'), N_BRANCH),
                  rdates(pd.Timestamp('2024-01-10'), pd.Timestamp('2025-09-20'), N_BRANCH)))
opened = pd.to_datetime(opened)
btier = tier[bp]
br = pd.DataFrame(dict(branch_id=np.arange(1, N_BRANCH + 1), pincode=pc.pincode.values[bp], opened_on=opened,
    branch_type=np.select([btier == 1, btier == 2, btier == 3], ['metro', 'urban', 'semi_urban'], 'rural'),
    lat=(pc.lat.values[bp] + rng.normal(0, .003, N_BRANCH)).round(6), lon=(pc.lon.values[bp] + rng.normal(0, .003, N_BRANCH)).round(6)))
br['branch_code'] = ['BR%03d' % i for i in br.branch_id]
br['name'] = [f"{pc.city.values[p]} Branch {i:02d}" for i, p in zip(br.branch_id, bp)]
br['closed_on'] = pd.NaT
T['branches'] = br[['branch_id', 'branch_code', 'name', 'pincode', 'opened_on', 'closed_on', 'branch_type', 'lat', 'lon']]
bq = np.clip(rng.normal(0, .45, N_BRANCH), -1, 1)             # hidden branch quality
anomaly = rng.choice(np.where(opened < pd.Timestamp('2020-01-01'))[0], 3, replace=False)  # drop in 2026
DPB = hav(pc.lat.values[:, None], pc.lon.values[:, None], br.lat.values[None, :], br.lon.values[None, :])  # km

emp = []
fn = ['Arun','Priya','Karthik','Divya','Suresh','Anita','Vikram','Meera','Rahul','Lakshmi','Imran','Sneha','Manoj','Kavya','Ravi','Pooja','Naveen','Deepa','Ajay','Nisha']
ln = ['Kumar','Sharma','Iyer','Reddy','Nair','Patel','Singh','Das','Menon','Gupta','Rao','Pillai','Khan','Joshi','Mehta','Bose','Naidu','Shah','Verma','Chopra']
nm = lambda: f"{rng.choice(fn)} {rng.choice(ln)}"
for b in range(N_BRANCH):
    t = btier[b]; n = int(rng.integers(9, 15) if t == 1 else rng.integers(6, 11) if t == 2 else rng.integers(5, 9) if t == 3 else rng.integers(4, 6))
    roles = ['branch_manager'] + ['relationship_manager'] * max(1, n // 4) + (['telecaller'] if t == 1 else [])
    roles += ['loan_officer'] * (n - len(roles))
    for k, ro in enumerate(roles):
        j = opened[b] if ro == 'branch_manager' else opened[b] + timedelta(days=int(rng.integers(0, 700)))
        left = pd.NaT
        if ro != 'branch_manager' and rng.random() < .12:
            l = j + timedelta(days=int(rng.integers(250, 1500)))
            if l < END: left = l
        emp.append([b + 1, nm(), ro, j, left])
        if left is not pd.NaT:   # replacement hired a month later
            emp.append([b + 1, nm(), ro, left + timedelta(days=30), pd.NaT])
em = pd.DataFrame(emp, columns=['branch_id', 'full_name', 'role', 'joined_on', 'left_on'])
em = em[em.joined_on <= END].reset_index(drop=True)
em.insert(0, 'employee_id', np.arange(1, len(em) + 1))
em['max_active_leads'] = 40; em['is_active'] = em.left_on.isna()
T['employees'] = em[['employee_id', 'branch_id', 'full_name', 'role', 'joined_on', 'left_on', 'max_active_leads', 'is_active']]

# ---------------- products, rules, policy ----------------
PC = ['GOLD', 'PERSONAL', 'BUSINESS', 'TW', 'CAR_USED', 'MICRO']
PNAME = ['Gold Loan', 'Personal Loan', 'Business Loan', 'Two-wheeler Loan', 'Used Car Loan', 'Micro Loan']
PCAT = ['gold', 'personal', 'business', 'vehicle', 'vehicle', 'micro']
PMIN = [10000, 50000, 100000, 30000, 100000, 20000]; PMAX = [2500000, 1500000, 5000000, 200000, 1500000, 150000]
TMIN = [3, 12, 12, 12, 12, 12]; TMAX = [24, 60, 84, 48, 72, 36]
BASE = np.array([12, 16.5, 15, 14.5, 15.5, 22.]); MED = np.array([80000, 250000, 600000, 90000, 450000, 60000])
MININC = np.array([10000, 25000, 30000, 15000, 30000, 8000]); PFEE = np.array([.5, 2, 1.5, 1, 1.25, 1.5])
TENS = [[6, 12, 18, 24], [12, 24, 36, 48, 60], [12, 24, 36, 60, 84], [12, 24, 36, 48], [24, 36, 48, 60, 72], [12, 18, 24, 36]]
LGD = np.array([.25, .55, .6, .5, .5, .65])
pr = pd.DataFrame(dict(product_id=range(1, 7), code=PC, name=PNAME, category=PCAT, min_amount=PMIN, max_amount=PMAX, min_tenure_m=TMIN, max_tenure_m=TMAX, is_active=True))
T['products'] = pr
sk = []
for e, ro in zip(em.employee_id, em.role):
    if ro != 'branch_manager':
        for p in rng.choice(6, int(rng.integers(2, 4)), replace=False): sk.append((e, p + 1))
sk = pd.DataFrame(sk, columns=['employee_id', 'product_id']); T['employee_skills'] = sk
skill_set = set(map(tuple, sk.values))
T['eligibility_rules'] = pd.DataFrame(dict(rule_id=range(1, 7), product_id=range(1, 7), rule_name='basic_eligibility',
    params=[json.dumps({"min_age": 21, "max_age": 65, "min_monthly_income": int(m), "max_pd_12m": .2}) for m in MININC],
    valid_from=pd.Timestamp('2024-01-01'), valid_to=pd.NaT))
pg = []
for p in range(6):
    for seg, adj in [('low_risk', -1.5), ('medium_risk', 0), ('high_risk', 2.0)]:
        pg.append((p + 1, seg, PMIN[p], PMAX[p], round(BASE[p] + adj - .5, 2), round(BASE[p] + adj + .5, 2), PFEE[p]))
pg = pd.DataFrame(pg, columns=['product_id', 'segment', 'min_amount', 'max_amount', 'min_rate', 'max_rate', 'processing_fee_pct'])
pg.insert(0, 'grid_id', range(1, len(pg) + 1)); pg['valid_from'] = pd.Timestamp('2024-01-01'); pg['valid_to'] = pd.NaT
T['pricing_grid'] = pg
T['policy_documents'] = pd.DataFrame(dict(doc_id=range(1, 7), product_id=range(1, 7), title=[f"{n} Policy" for n in PNAME], version='v1.0',
    status='approved', effective_from=pd.Timestamp('2024-01-01'), file_path=[f"policies/{c.lower()}_v1.pdf" for c in PC]))
ch = []
for p in range(6):
    texts = [f"{PNAME[p]} eligibility: applicants aged 21 to 65 with a monthly income of at least INR {MININC[p]:,}.",
             f"{PNAME[p]} amount and tenure: INR {PMIN[p]:,} to INR {PMAX[p]:,} for {TMIN[p]} to {TMAX[p]} months.",
             f"{PNAME[p]} pricing: indicative rates range from {BASE[p]-2:.1f}% to {BASE[p]+2.5:.1f}% per annum depending on risk grade.",
             f"{PNAME[p]} fees: processing fee of about {PFEE[p]}% of the sanctioned amount, plus applicable taxes.",
             f"{PNAME[p]} documents: identity proof, address proof, income proof and a recent photograph."]
    for i, tx in enumerate(texts): ch.append((p + 1, i, tx))
ch = pd.DataFrame(ch, columns=['doc_id', 'chunk_index', 'content']); ch.insert(0, 'chunk_id', range(1, len(ch) + 1)); T['policy_chunks'] = ch

# ---------------- competitors & rates ----------------
comp = pd.DataFrame(dict(competitor_id=range(1, 9), name=['Bank A', 'Bank B', 'NBFC X', 'NBFC Y', 'NBFC Z', 'Fintech P', 'Fintech Q', 'Cooperative Bank R'],
    competitor_type=['bank', 'bank', 'nbfc', 'nbfc', 'nbfc', 'fintech', 'fintech', 'other']))
T['competitors'] = comp
off = np.array([-1.8, -1.2, .6, 1.0, .2, 1.5, 2.2, -.5])
CATS = ['gold', 'personal', 'business', 'vehicle', 'micro']; CBASE = np.array([12, 16.5, 15, 15, 22.])
city_names = [c[0] for c in cities]; ctier = {c[0]: c[2] for c in cities}
NM = 34
trend = lambda m: .6 * np.minimum(m, 17) / 17 - .9 * np.maximum(0, m - 17) / 16
mi, ci_, ki = np.meshgrid(np.arange(NM), np.arange(len(city_names)), np.arange(5), indexing='ij')
mi, ci_, ki = mi.ravel(), ci_.ravel(), ki.ravel()
pick = np.argsort(rng.random((len(mi), 8)), axis=1)[:, :4]
cr = pd.DataFrame(dict(m=np.repeat(mi, 4), c=np.repeat(ci_, 4), k=np.repeat(ki, 4), comp=pick.ravel() + 1))
ctr = np.array([ctier[city_names[c]] for c in cr.c]); 
cr['rate'] = (CBASE[cr.k] + off[cr.comp - 1] + (ctr - 2) * .25 + trend(cr.m) + rng.normal(0, .4, len(cr))).round(2)
cr['observed_on'] = [START + pd.DateOffset(months=int(m)) + timedelta(days=int(d)) for m, d in zip(cr.m, rng.integers(0, 27, len(cr)))]
mgr_ids = em[em.role == 'branch_manager'].employee_id.values
vs = rng.choice(['verified', 'unverified', 'rejected'], len(cr), p=[.85, .12, .03])
T['competitor_rates'] = pd.DataFrame(dict(rate_id=np.arange(1, len(cr) + 1), competitor_id=cr.comp, product_category=[CATS[k] for k in cr.k],
    pincode=None, city=[city_names[c] for c in cr.c], rate_min=cr.rate, rate_max=(cr.rate + 2.5).round(2), tenure_min_m=12, tenure_max_m=60,
    processing_fee_pct=np.round(rng.choice([.5, 1, 1.5, 2], len(cr)), 2), observed_on=cr.observed_on,
    source=rng.choice(['public_website', 'sample_survey', 'branch_report'], len(cr)), verification_status=vs,
    verified_by=np.where(vs == 'unverified', None, rng.choice(mgr_ids, len(cr)))))
good = cr[vs != 'rejected']
best = good.loc[good.groupby(['m', 'c', 'k']).rate.idxmin()][['m', 'c', 'k', 'rate', 'comp']].rename(columns={'rate': 'comp_rate', 'comp': 'competitor_id'})

# ---------------- campaigns ----------------
camp = []
for m in range(33):
    for ch_ in ['web', 'social', 'search', 'whatsapp']:
        for _ in range(2):
            p = int(rng.integers(0, 6)); st = START + pd.DateOffset(months=m)
            camp.append((ch_, p + 1, st, st + pd.offsets.MonthEnd(0), round(float(rng.uniform(40000, 400000)), 2), m))
camp = pd.DataFrame(camp, columns=['channel', 'product_id', 'starts_on', 'ends_on', 'spend', 'm'])
camp.insert(0, 'campaign_id', range(1, len(camp) + 1)); camp['name'] = [f"{c.title()} {s:%b %Y} {PC[p-1]}" for c, s, p in zip(camp.channel, camp.starts_on, camp.product_id)]
T['campaigns'] = camp[['campaign_id', 'name', 'channel', 'product_id', 'starts_on', 'ends_on', 'spend']]

# ---------------- customer helpers ----------------
EMP = ['salaried', 'self_employed', 'business', 'farmer', 'other']
EP = np.array([[.45, .2, .2, .02, .13], [.38, .22, .22, .06, .12], [.28, .24, .22, .17, .09], [.14, .2, .18, .38, .10]])
EMED = np.array([30000, 34000, 52000, 20000, 18000]); TF = np.array([1.25, 1.0, .85, .72])
def draw_emp_inc(tr):
    e = (rng.random(len(tr))[:, None] > EP[tr - 1].cumsum(1)).sum(1).clip(0, 4)
    inc = EMED[e] * TF[tr - 1] * np.exp(rng.normal(0, .45, len(tr)))
    return e, inc.round(-2)
inc_z = lambda inc: np.clip((np.log(inc) - np.log(30000)) / .6, -2, 2)
# Use visibly non-dialable synthetic tokens instead of random real-format phone numbers.
# This prevents accidental contact with a real subscriber while preserving exact-match/dedup behaviour.
mob_pool = np.arange(1, 400001); rng.shuffle(mob_pool); mob_i = [0]
def mobiles(n):
    r = mob_pool[mob_i[0]:mob_i[0] + n]; mob_i[0] += n
    return np.array([f'SYNTHETIC-MOBILE-{int(x):06d}' for x in r], dtype=object)
def names(n): return [f"{a} {b}" for a, b in zip(rng.choice(fn, n), rng.choice(ln, n))]
def serve_branch(pin_idx, dates):
    out = np.zeros(len(pin_idx), int); d = DPB[pin_idx].copy()
    d[opened.values[None, :] > dates.values[:, None]] = np.inf
    return d.argmin(1), d.min(1)

# ---------------- legacy customers ----------------
pw0 = demand * np.exp(-DPB[:, opened < pd.Timestamp('2022-01-01')].min(1) / 25)
lp = rng.choice(P, N_LEGACY, p=pw0 / pw0.sum())
lon_ = rdates(pd.Timestamp('2020-01-01'), pd.Timestamp('2023-12-31'), N_LEGACY)
lb, _ = serve_branch(lp, pd.Series(lon_))
lemp, linc = draw_emp_inc(tier[lp])
lr = sig(rng.normal(1.2, 1, N_LEGACY) + .15 * inc_z(linc))
cust = pd.DataFrame(dict(full_name=names(N_LEGACY), mobile=mobiles(N_LEGACY), pincode=pc.pincode.values[lp], pin_i=lp, employment_type=[EMP[i] for i in lemp],
    monthly_income=linc, home_branch=lb + 1, onboarded_on=lon_, _r=lr))
cust['email'] = np.where(rng.random(N_LEGACY) < .6, [f"user{i}@example.com" for i in range(N_LEGACY)], None)
cust['birth_year'] = (cust.onboarded_on.dt.year - np.clip(rng.normal(36, 9, N_LEGACY), 21, 65)).astype(int)
cust['marketing_consent'] = rng.random(N_LEGACY) < .72

# ---------------- loan machinery ----------------
NEXT = [1]
def make_loans(cid, prod, branch, by, lead, disb, r, rate=None, amount=None, tenure=None):
    n = len(cid); a = np.clip(MED[prod] * np.exp(rng.normal(0, .5, n)), np.array(PMIN)[prod], np.array(PMAX)[prod]) if amount is None else amount
    a = a.round(-2) if amount is None else a
    ten = np.array([rng.choice(TENS[p]) for p in prod]) if tenure is None else tenure
    grade = np.where(r > .8, -1.5, np.where(r > .55, 0, 2.0))
    rt = BASE[prod] + grade + rng.normal(0, .3, n) if rate is None else rate
    df = pd.DataFrame(dict(loan_id=np.arange(NEXT[0], NEXT[0] + n), customer_id=cid, product_id=prod + 1, branch_id=branch, sourced_by=by, lead_id=lead,
        sanctioned_amount=a, disbursed_amount=(a * rng.uniform(.97, 1, n)).round(2), interest_rate=np.round(rt, 2), tenure_months=ten,
        processing_fee=(a * PFEE[prod] / 100).round(2), disbursed_on=pd.to_datetime(disb), _r=r))
    NEXT[0] += n; return df

def gen_inst(L):
    L = L.reset_index(drop=True); d = L.disbursed_on
    md = (END.year - d.dt.year) * 12 + (END.month - d.dt.month) - (END.day < d.dt.day).astype(int)
    nd = np.clip(md.values, 0, L.tenure_months.values)
    idx = np.repeat(np.arange(len(L)), nd); tot = nd.sum()
    k = np.arange(tot) - np.repeat(np.cumsum(nd) - nd, nd) + 1
    base = (d.dt.year * 12 + d.dt.month - 1).values[idx] + k
    due = pd.to_datetime(dict(year=base // 12, month=base % 12 + 1, day=np.minimum(d.dt.day.values[idx], 28)))
    i_ = L.interest_rate.values / 1200; n_ = L.tenure_months.values; pr_ = L.sanctioned_amount.values
    emi = pr_ * i_ / (1 - (1 + i_) ** -n_)
    r = L._r.values; ri = r[idx]
    isdef = rng.random(len(L)) < sig(-3.5 + 7 * (.5 - r))
    dk = np.where(isdef, rng.integers(3, np.maximum(n_, 4)), 10 ** 6)
    late = rng.random(tot) < (.05 + .55 * (1 - ri) ** 1.5)
    dpd = np.where(late, 1 + rng.exponential(3 + 12 * (1 - ri)), 0).astype(int).clip(0, 90)
    dflag = k >= dk[idx]
    paid_on = due + pd.to_timedelta(dpd, unit='D')
    unpaid = dflag | (paid_on > END)
    dpd = np.where(unpaid, (END - due).dt.days.clip(lower=0), dpd)
    inst = pd.DataFrame(dict(loan_id=L.loan_id.values[idx], installment_no=k, due_date=due, due_amount=emi[idx].round(2),
        paid_on=paid_on.where(~unpaid), paid_amount=np.where(unpaid, np.nan, emi[idx].round(2)), dpd=dpd))
    first_def = pd.Series(due.values).groupby(idx)[dflag].min() if False else None
    dd = pd.Series(pd.NaT, index=np.arange(len(L)), dtype='datetime64[ns]')
    fd = pd.DataFrame(dict(i=idx[dflag], due=due[dflag].values)).groupby('i').due.min()
    dd.loc[fd.index] = fd.values
    return inst, dd.values

L0 = make_loans(np.arange(1, N_LEGACY + 1), rng.choice(6, N_LEGACY, p=[.16, .28, .1, .2, .1, .16]), cust.home_branch.values, 0, np.nan, cust.onboarded_on, cust._r.values)
em_by_branch = {b: em[(em.branch_id == b) & (em.role.isin(['loan_officer', 'relationship_manager', 'telecaller']))] for b in range(1, N_BRANCH + 1)}
rm_by_branch = {b: em[(em.branch_id == b) & (em.role == 'relationship_manager')].employee_id.values for b in range(1, N_BRANCH + 1)}
cust['rm_id'] = [rng.choice(rm_by_branch[b]) for b in cust.home_branch]
L0['sourced_by'] = cust.rm_id.values
print('legacy done', round(time.time() - t0))

# ---------------- leads ----------------
SRC = ['web', 'social', 'search', 'whatsapp', 'referral', 'dsa', 'walk_in']
SP = [.27, .24, .15, .06, .09, .11, .08]; SRCQ = np.array([0, -.55, .15, .1, .85, .25, .95]); DIG = 4
hp = np.array([1, 1, 1, 1, 1, 2, 4, 6, 9, 12, 14, 14, 12, 11, 11, 12, 13, 14, 15, 14, 12, 8, 4, 2], float); hp /= hp.sum()
parts = []
for m in range(33):
    ms = START + pd.DateOffset(months=m); dim = ms.days_in_month
    n = int(2400 * (1 + .55 * m / 32) * (1.1 if ms >= GO_LIVE else 1))
    dist_m = np.where(opened.values[None, :] <= ms.to_datetime64(), DPB, np.inf)
    w = demand * np.exp(-dist_m.min(1) / 25); pi = rng.choice(P, n, p=w / w.sum())
    sec = (rng.integers(0, dim, n) * 86400 + rng.choice(24, n, p=hp) * 3600 + rng.integers(0, 3600, n))
    parts.append(pd.DataFrame(dict(m=m, pin_i=pi, created_at=ms + pd.to_timedelta(sec, unit='s'), b=dist_m[pi].argmin(1), dkm=dist_m[pi].min(1))))
Ld = pd.concat(parts).sort_values('created_at').reset_index(drop=True)
N = len(Ld); Ld.insert(0, 'lead_id', np.arange(1, N + 1))
Ld['source'] = rng.choice(len(SRC), N, p=SP); Ld['tier'] = tier[Ld.pin_i]
e, inc = draw_emp_inc(Ld.tier.values); Ld['emp'] = e; Ld['inc'] = inc
Ld['r'] = sig(rng.normal(1.2, 1, N) + .15 * inc_z(inc))
popw = np.array([.16, .28, .1, .2, .1, .16]); Ld['prod'] = rng.choice(6, N, p=popw)
Ld['campaign_id'] = np.nan
for (m, s), g in Ld[Ld.source < DIG].groupby(['m', 'source']):
    cs = camp[(camp.m == m) & (camp.channel == SRC[s])]
    pick_ = rng.integers(0, len(cs), len(g)); Ld.loc[g.index, 'campaign_id'] = cs.campaign_id.values[pick_]
    use = rng.random(len(g)) < .7; Ld.loc[g.index[use], 'prod'] = cs.product_id.values[pick_][use] - 1
Ld['req'] = np.clip(MED[Ld['prod']] * np.exp(rng.normal(0, .55, N)), np.array(PMIN)[Ld['prod']], np.array(PMAX)[Ld['prod']]).round(-2)
Ld['band'] = np.select([inc < 15000, inc < 30000, inc < 60000], ['<15k', '15-30k', '30-60k'], '60k+')
Ld['consent'] = rng.random(N) < .88
Ld['name'] = names(N); Ld['mobile'] = mobiles(N); Ld['email'] = np.where(rng.random(N) < .6, [f"lead{i}@example.com" for i in range(N)], None)
# existing customers returning as leads (5%)
Ld['customer_id'] = np.nan
by_pin = cust.groupby('pin_i').apply(lambda g: g.index.values + 1).to_dict()
for i in np.where(rng.random(N) < .05)[0]:
    c = by_pin.get(Ld.pin_i[i])
    if c is not None:
        cid = int(rng.choice(c)); Ld.loc[i, ['customer_id', 'mobile', 'name', 'inc', 'emp', 'r']] = [cid, cust.mobile[cid - 1], cust.full_name[cid - 1], cust.monthly_income[cid - 1], EMP.index(cust.employment_type[cid - 1]), cust._r[cid - 1]]
Ld['band'] = np.select([Ld.inc < 15000, Ld.inc < 30000, Ld.inc < 60000], ['<15k', '15-30k', '30-60k'], '60k+')
# duplicates (4%)
dup = np.zeros(N, bool); dup[rng.choice(np.arange(1000, N), int(N * .04), replace=False)] = True
Ld['duplicate_of'] = np.nan
for i in np.where(dup)[0]:
    j = i - int(rng.integers(1, 800))
    while dup[j]: j -= 1
    Ld.loc[i, ['mobile', 'duplicate_of']] = [Ld.mobile[j], Ld.lead_id[j]]
Ld['dup'] = dup
# staffing and workload
months = pd.date_range(START, '2026-11-01', freq='MS')
staff = {}
for mi_, ms in enumerate(months):
    me = ms + pd.offsets.MonthEnd(0)
    a = em[(em.joined_on <= me) & (em.left_on.isna() | (em.left_on > ms))].groupby('branch_id').size()
    for b, c in a.items(): staff[(b, mi_)] = c
cnt = Ld.groupby(['b', 'm']).size()
Ld['load'] = [cnt[(b, m)] / max(1, staff.get((b + 1, m), 1)) for b, m in zip(Ld.b, Ld.m)]
Ld['w'] = ((Ld.load - Ld.load.mean()) / Ld.load.std()).clip(-2, 3)
# employee assignment
Ld['emp_id'] = 0; Ld['skill'] = 0
for b in range(N_BRANCH):
    g = Ld[(Ld.b == b) & ~Ld.dup]; E = em_by_branch[b + 1]
    if len(g) == 0: continue
    ok = (E.joined_on.values[None, :] <= g.created_at.values[:, None]) & (E.left_on.isna().values[None, :] | (E.left_on.values[None, :] > g.created_at.values[:, None]))
    sm = np.array([[(e, p + 1) in skill_set for e in E.employee_id.values] for p in range(6)])[g['prod'].values]
    wt = ok * (1 + 2 * sm) + 1e-9; wt = wt / wt.sum(1, keepdims=True)
    ch_ = (rng.random(len(g))[:, None] > wt.cumsum(1)).sum(1).clip(0, len(E) - 1)
    Ld.loc[g.index, 'emp_id'] = E.employee_id.values[ch_]; Ld.loc[g.index, 'skill'] = sm[np.arange(len(g)), ch_].astype(int)
# ---- funnel ----
dig = Ld.source.values < DIG; agent = dig & (Ld.created_at.values >= GO_LIVE.to_datetime64())
resp = np.where(agent, np.exp(rng.normal(np.log(1.5), .6, N)), np.exp(rng.normal(np.log(120), 1.0, N)))
resp[Ld.source.values == 6] = 0
Ld['resp'] = resp; Ld['agent'] = agent
bqe = bq[Ld.b] - .5 * ((Ld.created_at - opened.values[Ld.b]).dt.days < 730) - 1.2 * (np.isin(Ld.b, anomaly) & (Ld.created_at >= pd.Timestamp('2026-03-01')))
srcq = SRCQ[Ld.source]; iz = inc_z(Ld.inc.values); sk_ = Ld.skill.values; ww = Ld.w.values
elig_ok = Ld.inc.values >= MININC[Ld['prod']]
nd = ~Ld.dup.values
pc_ = sig(1.9 - .5 * np.log1p(resp / 10) - .25 * ww - 2.5 * (~Ld.consent.values))
contacted = nd & ((rng.random(N) < pc_) | (Ld.source.values == 6))
pq = sig(.4 + .8 * srcq + .5 * iz + .3 * bqe + .4 * sk_ + 1.2 * (Ld.r.values - .77) - .2 * np.log1p(resp / 30) + np.where(elig_ok, 0, -3))
qualified = contacted & (rng.random(N) < pq)
pa = sig(.1 + .3 * bqe - .012 * Ld.dkm.values - .25 * ww + .4 * sk_ + .3 * srcq)
appt = qualified & (rng.random(N) < pa)
visited = appt & (rng.random(N) < .78 - .06 * (ww > 1))
# quotes
Ld['city'] = pc.city.values[Ld.pin_i]; cidx = {c: i for i, c in enumerate(city_names)}
Ld['k'] = np.array([CATS.index(PCAT[p]) for p in Ld['prod']])
q = Ld[visited][['lead_id', 'city', 'k', 'm', 'prod', 'r', 'created_at']].copy()
q['c'] = q.city.map(cidx); q['mm'] = q.m.clip(upper=NM - 1)
q = q.merge(best, left_on=['mm', 'c', 'k'], right_on=['m', 'c', 'k'], how='left', suffixes=('', '_b'))
q['comp_rate'] = q.comp_rate.fillna(q.comp_rate.mean())
grade = np.where(q.r > .8, -1.5, np.where(q.r > .55, 0, 2.0))
q['our'] = (BASE[q['prod']] + grade + .5 * trend(q.mm) + rng.normal(0, .4, len(q))).round(2)
q['gap'] = q.our - q.comp_rate
lv = Ld.set_index('lead_id')
lq = lv.loc[q.lead_id]
pw_ = sig(.55 - .55 * q.gap.values + .35 * bqe.values[(q.lead_id - 1).values] + .3 * lq.skill.values + .25 * (lq.tier.values >= 3) + .2 * SRCQ[lq.source.values])
q['won'] = rng.random(len(q)) < pw_
won_ids = set(q.lead_id[q.won])
Ld['won'] = Ld.lead_id.isin(won_ids)
print('funnel', N, 'nd', nd.sum(), 'contact', contacted.sum(), 'qual', qualified.sum(), 'appt', appt.sum(), 'visit', visited.sum(), 'won', Ld.won.sum(), round(Ld.won.sum() / N, 4)); sys.stdout.flush()
# timeline
ca = Ld.created_at
t_con = ca + pd.to_timedelta(resp, unit='m'); t_qual = t_con + pd.to_timedelta(rng.integers(5, 180, N), unit='m')
t_apset = t_qual + pd.to_timedelta(rng.integers(2, 60, N), unit='m'); t_sched = (t_apset + pd.to_timedelta(rng.integers(1, 8, N), unit='D')).dt.floor('h')
t_disb = (t_sched + pd.to_timedelta(rng.integers(1, 11, N), unit='D')).dt.normalize()
Ld['t_con'], Ld['t_qual'], Ld['t_apset'], Ld['t_sched'], Ld['t_disb'] = t_con, t_qual, t_apset, t_sched, t_disb
Ld['contacted'], Ld['qualified'], Ld['appt'], Ld['visited'] = contacted, qualified, appt, visited
print('leads done', round(time.time() - t0)); sys.stdout.flush()

# new customers + loans from won leads
w = Ld[Ld.won].sort_values('t_disb').copy()
has_c = w.customer_id.notna().values
newc = w[~has_c]
base_id = len(cust)
ids = np.arange(base_id + 1, base_id + 1 + len(newc))
nc = pd.DataFrame(dict(full_name=newc.name.values, mobile=newc.mobile.values, pincode=pc.pincode.values[newc.pin_i], pin_i=newc.pin_i.values,
    employment_type=[EMP[i] for i in newc.emp.astype(int)], monthly_income=newc.inc.values, home_branch=newc.b.values + 1, onboarded_on=newc.t_disb.values, _r=newc.r.values,
    email=newc.email.values, birth_year=(newc.t_disb.dt.year - np.clip(rng.normal(36, 9, len(newc)), 21, 65)).astype(int).values, marketing_consent=newc.consent.values))
nc['rm_id'] = [rng.choice(rm_by_branch[b]) for b in nc.home_branch]
cust = pd.concat([cust, nc], ignore_index=True)
w['cid'] = w.customer_id.astype('float'); w.loc[~has_c, 'cid'] = ids
qq = q.set_index('lead_id').loc[w.lead_id]
Lw = make_loans(w.cid.values.astype(int), w['prod'].values.astype(int), w.b.values + 1, w.emp_id.values, w.lead_id.values.astype(float), w.t_disb, w.r.values,
    rate=qq.our.values, amount=np.minimum(w.req.values * rng.uniform(.8, 1, len(w)), np.array(PMAX)[w['prod'].values.astype(int)]).round(-2))
loans = pd.concat([L0, Lw], ignore_index=True)
inst, dd = gen_inst(loans); loans['_default_on'] = dd
print('loans', len(loans), 'inst', len(inst), round(time.time() - t0)); sys.stdout.flush()

# ---------------- snapshots + offers ----------------
cust.insert(0, 'customer_id', np.arange(1, len(cust) + 1))
cust['onboarded_on'] = pd.to_datetime(cust.onboarded_on).astype('datetime64[ns]')
cu = cust.set_index('customer_id'); NC = len(cu)
CIZ = inc_z(cu.monthly_income.values); R = cu._r.values; tier_c = tier[cu.pin_i.values]
aff = np.zeros((NC, 6)); e_ = np.array([EMP.index(x) for x in cu.employment_type])
aff[e_ == 2, 2] = 2.5; aff[e_ == 1, 2] = 1.5; aff[e_ == 3, 5] = 2; aff[e_ == 3, 0] = 1.5
aff[e_ == 0, 1] = 1.8; aff[e_ == 0, 3] = 1.3; aff[e_ == 0, 4] = 1.5; aff += 1
dates = [pd.Timestamp(y, m, 1) + pd.offsets.MonthEnd(0) for y in (2024, 2025, 2026) for m in (3, 6, 9, 12) if pd.Timestamp(y, m, 1) <= pd.Timestamp('2026-09-30')]
snaps, offers = [], []
inst_all = [inst]
for D in dates:
    ld = loans[loans.disbursed_on <= D]
    cend = ld.disbursed_on + pd.to_timedelta(ld.tenure_months * 30.44, unit='D')
    act = ld[(cend > D) & (ld._default_on.isna() | (ld._default_on > D))]
    frac = ((D - act.disbursed_on).dt.days / (act.tenure_months * 30.44)).clip(0, 1)
    outs = act.sanctioned_amount * (1 - frac)
    g = pd.DataFrame(dict(c=act.customer_id, out=outs, rev=outs * act.interest_rate / 1200, p=act.product_id, lgd=LGD[act.product_id - 1]))
    agg = g.groupby('c').agg(active_loans=('out', 'size'), outstanding=('out', 'sum'), revenue_month=('rev', 'sum'), products_held=('p', 'nunique'), lgd=('lgd', 'mean'))
    ii = pd.concat(inst_all); ii = ii[(ii.due_date <= D) & (ii.due_date > D - pd.Timedelta(days=365))]
    dpd_asof = np.where(ii.paid_on.notna() & (ii.paid_on <= D), ii.dpd, (D - ii.due_date).dt.days.clip(lower=0))
    mx = pd.Series(dpd_asof, index=ii.loan_id.values).groupby(ii.loan_id.map(loans.set_index('loan_id').customer_id).values).max()
    ids_ = cu.index[cu.onboarded_on <= D]
    s = pd.DataFrame(index=ids_).join(agg).fillna(0)
    s['max_dpd_12m'] = mx.reindex(ids_).fillna(0).astype(int)
    s['servicing_cost'] = (s.active_loans * 120 + (s.active_loans > 0) * 60) * np.where(tier_c[ids_ - 1] == 1, 1.2, 1)
    days = np.minimum(rng.exponential(110, len(s)), (D - cu.onboarded_on[ids_]).dt.days.values)
    s['last_contact_on'] = D - pd.to_timedelta(days, unit='D')
    s['pd_12m'] = np.clip(sig(-4.2 + 5.2 * (1 - R[ids_ - 1]) + .03 * s.max_dpd_12m), .001, .95).round(4)
    s['lgd'] = s.lgd.where(s.lgd > 0, .5).round(3); s['is_active'] = s.active_loans > 0
    s['snapshot_month'] = D; s.index.name = 'customer_id'
    snaps.append(s.reset_index())
    # offers (90-day outcomes must be observable)
    if D <= pd.Timestamp('2026-06-30'):
        held = np.zeros((NC, 6), bool); held[act.customer_id.values - 1, act.product_id.values - 1] = True
        cand = s[(s.is_active) & cu.marketing_consent.reindex(s.index).values & ((D - cu.onboarded_on.reindex(s.index)).dt.days.values > 30)]
        ci2 = cand.index.values - 1
        ps_ = .10 + .06 * (CIZ[ci2] > .5) + .04 * (cand.products_held.values >= 2)
        sel = ci2[rng.random(len(ci2)) < ps_]; sc = cu.index.values[sel]
        sm = s.loc[sc]
        el = (cu.monthly_income.values[sel][:, None] >= MININC[None, :]) & ~held[sel] & (sm.pd_12m.values[:, None] < .2)
        wts = popw[None, :] * el * aff[sel]; ok = wts.sum(1) > 0
        sel, sc, sm, wts = sel[ok], sc[ok], sm[ok], wts[ok]
        prod = (rng.random(len(sel))[:, None] > (wts / wts.sum(1, keepdims=True)).cumsum(1)).sum(1).clip(0, 5)
        ctrl = rng.random(len(sel)) < .10
        lastc = (D - sm.last_contact_on).dt.days.values
        sure = (CIZ[sel] > .8) & (sm.products_held.values >= 2)
        base_z = -3.9 + .55 * CIZ[sel] + .6 * (R[sel] > .7) - .8 * (sm.max_dpd_12m.values > 30) + .35 * (sm.products_held.values == 1) + .5 * ((D - cu.onboarded_on.iloc[sel]).dt.days.values >= 730) + .6 * np.log(aff[sel, prod])
        up = np.where(ctrl, 0, .95 * (lastc > 180) + .15 * (lastc <= 180) - .55 * sure)
        acc = rng.random(len(sel)) < sig(base_z + up)
        out_on = D + pd.to_timedelta(rng.integers(5, 80, len(sel)), unit='D')
        oc = np.where(acc, 'accepted', np.where(ctrl, 'no_response', np.where(rng.random(len(sel)) < .35, 'declined', 'no_response')))
        of = pd.DataFrame(dict(_lastc=lastc, _sure=sure, customer_id=sc, product_id=prod + 1, offered_on=D, channel=np.where(ctrl, None, rng.choice(['call', 'whatsapp', 'branch', 'sms'], len(sel))),
            offered_by=np.where(ctrl, np.nan, cu.rm_id.values[sel]), is_control=ctrl, outcome=oc, outcome_on=pd.NaT))
        of.loc[oc == 'accepted', 'outcome_on'] = out_on[acc]
        of.loc[oc == 'declined', 'outcome_on'] = (D + pd.to_timedelta(rng.integers(3, 40, (oc == 'declined').sum()), unit='D'))
        a_ = of[of.outcome == 'accepted']; ai = a_.customer_id.values - 1
        nl = make_loans(a_.customer_id.values, a_.product_id.values - 1, cu.home_branch.values[ai], cu.rm_id.values[ai], np.nan, a_.outcome_on, R[ai],
                        amount=(MED[a_.product_id.values - 1] * np.exp(rng.normal(-.2, .4, len(a_)))).clip(np.array(PMIN)[a_.product_id.values - 1], np.array(PMAX)[a_.product_id.values - 1]).round(-2))
        ni, nd_ = gen_inst(nl); nl['_default_on'] = nd_
        loans = pd.concat([loans, nl], ignore_index=True); inst_all.append(ni)
        of['loan_id'] = np.nan; of.loc[of.outcome == 'accepted', 'loan_id'] = nl.loan_id.values
        offers.append(of)
    print('snapshot', D.date(), round(time.time() - t0)); sys.stdout.flush()
inst = pd.concat(inst_all)
snaps = pd.concat(snaps); offers = pd.concat(offers); offers.insert(0, 'offer_id', range(1, len(offers) + 1))

# =============== finalise tables ===============
print('finalising', round(time.time() - t0)); sys.stdout.flush()
def I(s): return pd.array(s, dtype='Int64')
inst['unp'] = inst.paid_on.isna()
ia = inst.groupby('loan_id').agg(n=('installment_no', 'size'), unpaid=('unp', 'sum'), last_paid=('paid_on', 'max'))
loans = loans.merge(ia, left_on='loan_id', right_index=True, how='left'); loans[['n', 'unpaid']] = loans[['n', 'unpaid']].fillna(0)
closed = (loans.n == loans.tenure_months) & (loans.unpaid == 0) & loans._default_on.isna()
loans['status'] = np.where(loans._default_on.notna(), 'written_off', np.where(closed, 'closed', 'active'))
loans['closed_on'] = loans.last_paid.where(closed)
loans = loans.sort_values('loan_id')
# quotes
q = q.reset_index(drop=True); lw = loans[loans.lead_id.notna()].set_index('lead_id')
lq = Ld.set_index('lead_id').loc[q.lead_id]
qa = np.where(q.won.values, lw.sanctioned_amount.reindex(q.lead_id).values, (lq.req.values * rng.uniform(.8, 1, len(q))).round(-2))
qt = np.where(q.won.values, lw.tenure_months.reindex(q.lead_id).values, [rng.choice(TENS[p]) for p in q['prod']]).astype(int)
lost_r = np.where((q.gap.values > 1.2) & (rng.random(len(q)) < .7), 'price', rng.choice(['documents', 'customer_declined', 'competitor_offer', 'timing'], len(q)))
quotes = pd.DataFrame(dict(quote_id=np.arange(1, len(q) + 1), lead_id=q.lead_id.values, customer_id=I(lq.customer_id.values), product_id=q['prod'].values + 1,
    branch_id=lq.b.values + 1, employee_id=lq.emp_id.values, quoted_on=lq.t_sched.dt.normalize().values, amount=qa, tenure_months=qt, our_rate=q.our.values,
    competitor_id=I(q.competitor_id.values), competitor_rate=q.comp_rate.round(2).values, outcome=np.where(q.won, 'won', 'lost'),
    lost_reason=np.where(q.won, None, lost_r), loan_id=I(lw.loan_id.reindex(q.lead_id).values)))
T['quotes'] = quotes
lostmap = dict(zip(q.lead_id, np.where(q.won, None, lost_r)))
# leads table
st = np.where(Ld.dup, 'duplicate', np.where(Ld.won, 'disbursed', 'lost'))
lr_ = np.where(~Ld.contacted, 'unreachable', np.where(~Ld.qualified, np.where(~elig_ok, 'not_eligible', 'not_interested'),
      np.where(~Ld.appt, 'not_interested', np.where(~Ld.visited, 'no_show', [lostmap.get(i) for i in Ld.lead_id]))))
lr_ = np.where(Ld.dup | Ld.won, None, lr_)
adel = np.where(Ld.agent, rng.integers(5, 30, N), rng.integers(60, 3600, N))
T['leads'] = pd.DataFrame(dict(lead_id=Ld.lead_id, created_at=Ld.created_at, campaign_id=I(Ld.campaign_id), source=[SRC[i] for i in Ld.source], full_name=Ld['name'],
    mobile=Ld.mobile, email=Ld.email, pincode=pc.pincode.values[Ld.pin_i], product_interest=Ld['prod'] + 1, requested_amount=Ld.req, employment_type=[EMP[i] for i in Ld.emp.astype(int)],
    income_band=Ld.band, consent_to_contact=Ld.consent, customer_id=I(Ld.customer_id), duplicate_of=I(Ld.duplicate_of), conversion_score=np.nan,
    assigned_to=I(np.where(Ld.dup, np.nan, Ld.emp_id)), assigned_at=Ld.created_at + pd.to_timedelta(adel, unit='s'), status=st, lost_reason=lr_))
# stage events
def ev(mask, stage, ts, actor):
    return pd.DataFrame(dict(lead_id=Ld.lead_id[mask].values, stage=stage, occurred_at=ts[mask].values, actor_type=actor[mask] if hasattr(actor, '__len__') and not isinstance(actor, str) else actor))
act_ = np.where(Ld.agent, 'agent', 'employee')
last_t = Ld.t_sched.where(Ld.visited, Ld.t_apset.where(Ld.appt, Ld.t_qual.where(Ld.qualified, Ld.t_con.where(Ld.contacted, Ld.created_at))))
lost_m = (~Ld.dup) & (~Ld.won)
evs = pd.concat([ev(~Ld.dup, 'new', Ld.created_at, 'system'), ev(Ld.dup, 'duplicate', Ld.created_at, 'system'), ev(Ld.contacted, 'contacted', Ld.t_con, act_),
    ev(Ld.qualified, 'qualified', Ld.t_qual, act_), ev(Ld.appt, 'appointment_set', Ld.t_apset, act_), ev(Ld.visited, 'visited', Ld.t_sched, 'employee'),
    ev(Ld.won, 'sanctioned', Ld.t_sched + pd.Timedelta(hours=26), 'employee'), ev(Ld.won, 'disbursed', Ld.t_disb + pd.Timedelta(hours=11), 'system'),
    ev(lost_m, 'lost', last_t + pd.Timedelta(days=7), 'system')])
evs = evs[evs.occurred_at <= END + pd.Timedelta(days=1)].sort_values(['occurred_at', 'lead_id']).reset_index(drop=True)
evs.insert(0, 'event_id', np.arange(1, len(evs) + 1)); T['lead_stage_events'] = evs
# appointments
ap = Ld[Ld.appt].copy()
stat = np.where(ap.visited, 'completed', np.where(rng.random(len(ap)) < .75, 'no_show', 'cancelled'))
T['appointments'] = pd.DataFrame(dict(appointment_id=np.arange(1, len(ap) + 1), lead_id=ap.lead_id.values, customer_id=I(ap.customer_id.values), employee_id=ap.emp_id.values,
    branch_id=ap.b.values + 1, appt_type=np.where(rng.random(len(ap)) < np.where(ap.tier.values >= 3, .35, .2), 'field_visit', 'branch_visit'), scheduled_at=ap.t_sched.values, status=stat))
# interactions
cl = Ld[Ld.contacted]
chn = np.where(cl.source == 6, 'visit', np.where(cl.agent & (cl.source == 0), 'web_chat', np.where(cl.agent & (cl.source == 3), 'whatsapp', np.where(cl.agent, 'web_chat', 'call'))))
actor = np.where(cl.agent, 'agent', 'employee'); pn = [PNAME[p] for p in cl['prod']]
m1 = [f"Hello! Thanks for your interest in a {p}. How much would you like to borrow?" if a == 'agent' else f"Hi, calling from your nearest branch about your {p} enquiry." for p, a in zip(pn, actor)]
rep = ['Around the amount I mentioned in the form.', 'Yes, I am interested. Please share details.', 'I need it within a week.', 'What documents do I need?']
rows = [pd.DataFrame(dict(lead_id=cl.lead_id.values, occurred_at=cl.t_con.values, channel=chn, direction='outbound', actor_type=actor, message=m1)),
        pd.DataFrame(dict(lead_id=cl.lead_id.values, occurred_at=(cl.t_con + pd.to_timedelta(rng.integers(1, 30, len(cl)), unit='m')).values, channel=chn, direction='inbound', actor_type='customer', message=rng.choice(rep, len(cl))))]
cq = Ld[Ld.qualified]; i2 = np.where(Ld.contacted)[0]; mapc = pd.Series(chn, index=cl.lead_id.values); ch2 = mapc.reindex(cq.lead_id).values; ac2 = np.where(cq.agent, 'agent', 'employee')
rows.append(pd.DataFrame(dict(lead_id=cq.lead_id.values, occurred_at=cq.t_qual.values, channel=ch2, direction='outbound', actor_type=ac2,
    message=['Thanks. Based on your details you look eligible. Shall I book a branch visit?'] * len(cq))))
rows.append(pd.DataFrame(dict(lead_id=cq.lead_id.values, occurred_at=(cq.t_qual + pd.to_timedelta(rng.integers(1, 45, len(cq)), unit='m')).values, channel=ch2, direction='inbound', actor_type='customer',
    message=rng.choice(['Yes, please book a visit.', 'Let me check and get back.', 'Tomorrow evening works for me.'], len(cq)))))
ca2 = Ld[Ld.appt]
rows.append(pd.DataFrame(dict(lead_id=ca2.lead_id.values, occurred_at=ca2.t_apset.values, channel=mapc.reindex(ca2.lead_id).values, direction='outbound', actor_type=np.where(ca2.agent, 'agent', 'employee'),
    message=['Your visit is confirmed. Please carry identity, address and income proof.'] * len(ca2))))
ints = pd.concat(rows); ints = ints[ints.occurred_at <= END].sort_values('occurred_at').reset_index(drop=True)
ints.insert(0, 'interaction_id', np.arange(1, len(ints) + 1)); ints['customer_id'] = I([np.nan] * len(ints)); T['interactions'] = ints[['interaction_id', 'lead_id', 'customer_id', 'occurred_at', 'channel', 'direction', 'actor_type', 'message']]
# customers
T['customers'] = pd.DataFrame(dict(customer_id=cust.customer_id, full_name=cust.full_name, mobile=cust.mobile, email=cust.email, birth_year=cust.birth_year, employment_type=cust.employment_type,
    monthly_income=cust.monthly_income, pincode=cust.pincode, home_branch_id=cust.home_branch, rm_id=cust.rm_id, onboarded_on=cust.onboarded_on, marketing_consent=cust.marketing_consent,
    consent_updated_at=cust.onboarded_on))
lcols = ['loan_id', 'customer_id', 'product_id', 'branch_id', 'sourced_by', 'lead_id', 'sanctioned_amount', 'disbursed_amount', 'interest_rate', 'tenure_months', 'processing_fee', 'disbursed_on', 'status', 'closed_on']
T['loans'] = loans[lcols].copy(); T['loans']['lead_id'] = I(T['loans'].lead_id)
inst = inst.sort_values(['loan_id', 'installment_no']); T['loan_installments'] = inst[['loan_id', 'installment_no', 'due_date', 'due_amount', 'paid_on', 'paid_amount', 'dpd']]
sn = snaps.copy()
for c_, d_ in [('outstanding', 2), ('revenue_month', 2), ('servicing_cost', 2)]: sn[c_] = sn[c_].round(d_)
for c_ in ['products_held', 'active_loans']: sn[c_] = sn[c_].astype(int)
T['customer_snapshots'] = sn[['customer_id', 'snapshot_month', 'products_held', 'active_loans', 'outstanding', 'max_dpd_12m', 'revenue_month', 'servicing_cost', 'last_contact_on', 'pd_12m', 'lgd', 'is_active']]
off_ = offers.copy(); off_['offered_by'] = I(off_.offered_by); off_['loan_id'] = I(off_.loan_id)
T['offers'] = off_[['offer_id', 'customer_id', 'product_id', 'offered_on', 'channel', 'offered_by', 'is_control', 'outcome', 'outcome_on', 'loan_id']]
# branch monthly ops
vis = T['appointments'][T['appointments'].status == 'completed']; vis = vis.groupby([vis.branch_id, vis.scheduled_at.dt.year * 12 + vis.scheduled_at.dt.month - 1]).size()
bo = []; RENT = {1: 180000, 2: 110000, 3: 70000, 4: 55000}
for b in range(N_BRANCH):
    for mi_, ms in enumerate(months):
        if opened[b] > ms + pd.offsets.MonthEnd(0) or (b + 1, mi_) not in staff: continue
        sc_ = staff[(b + 1, mi_)]; v = vis.get((b + 1, ms.year * 12 + ms.month - 1), 0)
        bo.append((b + 1, ms, sc_, int(max(0, 25 * sc_ * (1.3 if btier[b] == 1 else 1) + 2.5 * v + rng.normal(0, 25))),
                   round(RENT[btier[b]] * rng.normal(1, .04) + sc_ * 36000 * rng.normal(1, .03), 2)))
T['branch_monthly_ops'] = pd.DataFrame(bo, columns=['branch_id', 'month', 'staff_count', 'footfall', 'operating_cost'])
# copilot sessions
cs = Ld[Ld.visited & (Ld.created_at >= GO_LIVE) & ~Ld.dup]; cs = cs.sample(min(2500, len(cs)), random_state=1)
rows = []
for i, r_ in enumerate(cs.itertuples()):
    p = int(r_.prod); el = bool(r_.inc >= MININC[p]); lo, hi = BASE[p] - .5, BASE[p] + .5
    rows.append((i + 1, r_.emp_id, r_.lead_id, r_.t_sched - pd.Timedelta(hours=3), f"What can I offer a customer with a monthly income of {int(r_.inc)} who wants a {PNAME[p]} of {int(r_.req)}?",
        json.dumps({"monthly_income": int(r_.inc), "employment_type": EMP[int(r_.emp)], "requested_amount": int(r_.req), "product": PC[p]}),
        json.dumps({"eligible": el, "indicative_rate_range": [round(lo, 2), round(hi, 2)]}),
        (f"Eligible for a {PNAME[p]}. Indicative rate {lo:.1f}% to {hi:.1f}% p.a. Documents: identity, address and income proof." if el else f"Income is below the minimum of INR {MININC[p]:,} for a {PNAME[p]}."),
        '{%d,%d}' % (p * 5 + 1, p * 5 + 2), int(rng.choice([-1, 0, 1], p=[.05, .4, .55]))))
T['copilot_sessions'] = pd.DataFrame(rows, columns=['session_id', 'employee_id', 'lead_id', 'started_at', 'question', 'inputs', 'rule_result', 'answer', 'cited_chunks', 'feedback'])
T['copilot_sessions'].insert(3, 'customer_id', I([np.nan] * len(T['copilot_sessions'])))

# =============== write CSVs + load script ===============
ORDER = ['pincodes', 'pincode_stats', 'branches', 'employees', 'products', 'employee_skills', 'eligibility_rules', 'pricing_grid', 'policy_documents', 'policy_chunks',
         'competitors', 'competitor_rates', 'campaigns', 'customers', 'leads', 'loans', 'loan_installments', 'customer_snapshots', 'lead_stage_events', 'interactions',
         'appointments', 'copilot_sessions', 'offers', 'quotes', 'branch_monthly_ops']
def fmt(df):
    df = df.copy()
    for c in df.columns:
        if pd.api.types.is_datetime64_any_dtype(df[c]):
            full = df[c].dropna().dt.normalize().eq(df[c].dropna()).all()
            df[c] = df[c].dt.strftime('%Y-%m-%d' if full else '%Y-%m-%d %H:%M:%S')
        elif df[c].dtype == float and c in ('sanctioned_amount', 'disbursed_amount', 'processing_fee', 'due_amount', 'paid_amount', 'amount', 'requested_amount', 'monthly_income'):
            df[c] = df[c].round(2)
    return df
sql = ["-- Load synthetic data (run from the folder that contains synthetic_data/). Requires nbfc_schema.sql applied first.", "SET search_path = nbfc;"]
for t in ORDER:
    df = fmt(T[t]); df.to_csv(f"{OUT}/{t}.csv", index=False)
    sql.append(f"\\copy nbfc.{t} ({', '.join(df.columns)}) FROM 'synthetic_data/{t}.csv' CSV HEADER")
sql.append("""-- reset identity sequences after loading explicit ids
DO $$ DECLARE r record; BEGIN
 FOR r IN SELECT c.table_name, c.column_name FROM information_schema.columns c WHERE c.table_schema='nbfc' AND c.is_identity='YES' LOOP
  EXECUTE format('SELECT setval(pg_get_serial_sequence(%L,%L), COALESCE((SELECT max(%I) FROM nbfc.%I),1))', 'nbfc.'||r.table_name, r.column_name, r.column_name, r.table_name);
 END LOOP; END $$;""")
open(f"{OUT}/load_data.sql", 'w').write('\n'.join(sql))
print('written', {t: len(T[t]) for t in ORDER}, round(time.time() - t0))

# =============== validation of planted patterns ===============
rep_ = []; P_ = lambda *a: rep_.append(' '.join(str(x) for x in a))
nd_ = Ld[~Ld.dup]; P_('== Planted-pattern checks ==')
P_('Overall lead -> disbursed rate (non-duplicate leads): %.1f%%' % (100 * nd_.won.mean()))
b_ = pd.cut(nd_.resp[nd_.source < 6], [-1, 5, 60, 240, 1e9], labels=['<5 min', '5-60 min', '1-4 h', '>4 h'])
P_('Lead->disbursed by first-response time:', (nd_[nd_.source < 6].groupby(b_, observed=True).won.mean() * 100).round(1).to_dict())
P_('Lead->disbursed by source:', (nd_.groupby(nd_.source.map(dict(enumerate(SRC)))).won.mean() * 100).round(1).to_dict())
dg = nd_[nd_.source < DIG]; P_('Digital leads, median first response (min): before agent %.0f, after agent %.1f' % (dg[dg.created_at < GO_LIVE].resp.median(), dg[dg.created_at >= GO_LIVE].resp.median()))
P_('Digital lead->disbursed: before agent %.1f%%, after agent %.1f%%' % (100 * dg[dg.created_at < GO_LIVE].won.mean(), 100 * dg[dg.created_at >= GO_LIVE].won.mean()))
yng = (Ld.created_at - opened.values[Ld.b]).dt.days < 730; P_('Lead->disbursed: branches <2 yrs old %.1f%% vs older %.1f%%' % (100 * nd_[yng[nd_.index]].won.mean(), 100 * nd_[~yng[nd_.index]].won.mean()))
lb_ = loans[loans.lead_id.notna()]; bm = lb_.groupby([lb_.branch_id, lb_.disbursed_on.dt.to_period('M')]).sanctioned_amount.sum().unstack(fill_value=0)
an = [int(a) + 1 for a in anomaly]; pre = bm.loc[an, [c for c in bm.columns if pd.Period('2025-09') <= c < pd.Period('2026-03')]].mean(axis=1); post = bm.loc[an, [c for c in bm.columns if c >= pd.Period('2026-03')]].mean(axis=1)
P_('Anomaly branches %s: avg monthly lead-sourced disbursement fell %s%% after Mar-2026' % (an, ((post / pre - 1) * 100).round(0).tolist()))
qg = q.assign(gb=pd.cut(q.gap, [-9, 0, 1, 2, 9], labels=['we are cheaper', 'gap 0-1pp', 'gap 1-2pp', 'gap >2pp'])); P_('Quote win rate by price gap:', (qg.groupby('gb', observed=True).won.mean() * 100).round(1).to_dict())
o = offers; ob = o[o.outcome.notna()].copy(); ob['acc'] = ob.outcome == 'accepted'
P_('Cross-sell acceptance: control %.1f%% vs contacted %.1f%% (n=%d / %d)' % (100 * ob[ob.is_control].acc.mean(), 100 * ob[~ob.is_control].acc.mean(), ob.is_control.sum(), (~ob.is_control).sum()))
seg = np.where(ob._sure, 'sure things', np.where(ob._lastc > 180, 'dormant (>180d no contact)', 'others'))
for sname in ['dormant (>180d no contact)', 'sure things', 'others']:
    mk = seg == sname; P_('  uplift (contacted - control) in %s: %+.1f pp' % (sname, 100 * (ob[mk & ~ob.is_control].acc.mean() - ob[mk & ob.is_control].acc.mean())))
lo_ = loans.merge(cust[['customer_id', '_r']], on='customer_id', suffixes=('', '_c')); gr = pd.cut(lo_._r_c, [0, .55, .8, 1], labels=['high risk', 'medium', 'low risk'])
P_('Written-off share by risk grade:', (lo_.groupby(gr, observed=True).status.apply(lambda s: (s == 'written_off').mean() * 100)).round(1).to_dict())
d_nb = DPB.min(1); lc = Ld.groupby('pin_i').size().reindex(range(P), fill_value=0); P_('Leads per pincode vs distance to nearest branch (km bins):', (lc.groupby(pd.cut(d_nb, [-1, 5, 15, 30, 60, 1e4])).mean()).round(0).to_dict())
P_('Leads meeting product income minimum: %.0f%%' % (100 * elig_ok.mean()))
P_('Funnel (all leads %d): contacted %d, qualified %d, appointment %d, visited %d, disbursed %d' % (N, contacted.sum(), qualified.sum(), appt.sum(), visited.sum(), Ld.won.sum()))
# referential integrity
def fk(child, col, parent, pcol):
    c = T[child][col].dropna(); return int((~c.isin(T[parent][pcol])).sum())
chk = {'loans.customer_id': fk('loans', 'customer_id', 'customers', 'customer_id'), 'loans.lead_id': fk('loans', 'lead_id', 'leads', 'lead_id'), 'leads.assigned_to': fk('leads', 'assigned_to', 'employees', 'employee_id'),
       'installments.loan_id': fk('loan_installments', 'loan_id', 'loans', 'loan_id'), 'quotes.lead_id': fk('quotes', 'lead_id', 'leads', 'lead_id'), 'offers.loan_id': fk('offers', 'loan_id', 'loans', 'loan_id'),
       'snapshots.customer_id': fk('customer_snapshots', 'customer_id', 'customers', 'customer_id'), 'customers.rm_id': fk('customers', 'rm_id', 'employees', 'employee_id'), 'leads.duplicate_of': fk('leads', 'duplicate_of', 'leads', 'lead_id')}
P_('== Referential integrity (orphan rows, expect 0) =='); P_(chk)
P_('Mobile duplicates among non-duplicate leads (expect ~returning customers only):', int(nd_.mobile.duplicated().sum()))
open(f"{OUT}/validation_report.txt", 'w').write('\n'.join(rep_)); print('\n'.join(rep_))
