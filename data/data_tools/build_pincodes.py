"""Build real pincodes for the 25 Meridian cities from the India Post directory (indiapins package, MIT;
underlying data: India Post / Government of India open data). Run once; output is committed in data/real/."""
import numpy as np, pandas as pd
rng = np.random.default_rng(11)
import os, bz2, json, importlib.util   # needs: pip install indiapins
root = os.path.dirname(importlib.util.find_spec('indiapins').origin)
df = pd.DataFrame([json.loads(l) for l in bz2.open(os.path.join(root, 'pins.json.bz2'), 'rt') if l.strip()])
df['lat'] = pd.to_numeric(df.Latitude, errors='coerce'); df['lon'] = pd.to_numeric(df.Longitude, errors='coerce')
df = df.dropna(subset=['lat', 'lon']); df = df[df.lat.between(6, 37.5) & df.lon.between(68, 98)]
df['Pincode'] = df.Pincode.astype(str).str.zfill(6)
def centroid(g):
    la, lo = g.lat.median(), g.lon.median()
    d = np.hypot(g.lat - la, (g.lon - lo) * np.cos(np.radians(la))) * 111
    g = g[d <= 30] if (d <= 30).any() else g
    return pd.Series(dict(lat=g.lat.mean(), lon=g.lon.mean(), n_offices=len(g), district=(g.District.dropna().mode().tolist() or [''])[0], state=(g.State.dropna().mode().tolist() or [''])[0]))
df = df.dropna(subset=['District', 'State'])
pc = df.groupby('Pincode').apply(centroid, include_groups=False).reset_index()
print('pincodes with coordinates:', len(pc))
def hav(la1, lo1, la2, lo2):
    p = np.pi / 180; a = np.sin((la2 - la1) * p / 2) ** 2 + np.cos(la1 * p) * np.cos(la2 * p) * np.sin((lo2 - lo1) * p / 2) ** 2
    return 12742 * np.arcsin(np.sqrt(a))
cities = [('Chennai','Tamil Nadu',1,13.08,80.27,14),('Coimbatore','Tamil Nadu',2,11.00,76.96,10),('Erode','Tamil Nadu',3,11.34,77.72,6),
 ('Tiruppur','Tamil Nadu',3,11.11,77.34,6),('Salem','Tamil Nadu',3,11.66,78.15,6),('Madurai','Tamil Nadu',2,9.93,78.12,8),
 ('Bengaluru','Karnataka',1,12.97,77.59,14),('Mysuru','Karnataka',2,12.30,76.64,6),('Hyderabad','Telangana',1,17.39,78.49,12),
 ('Vijayawada','Andhra Pradesh',2,16.51,80.65,6),('Kochi','Kerala',2,9.93,76.27,8),('Mumbai','Maharashtra',1,19.07,72.88,14),
 ('Pune','Maharashtra',1,18.52,73.86,10),('Nagpur','Maharashtra',2,21.15,79.09,6),('Ahmedabad','Gujarat',1,23.02,72.57,10),
 ('Surat','Gujarat',2,21.17,72.83,6),('Jaipur','Rajasthan',2,26.91,75.79,8),('Delhi','Delhi',1,28.61,77.21,14),
 ('Lucknow','Uttar Pradesh',2,26.85,80.95,8),('Kanpur','Uttar Pradesh',3,26.45,80.33,5),('Indore','Madhya Pradesh',2,22.72,75.86,7),
 ('Bhopal','Madhya Pradesh',2,23.26,77.41,5),('Kolkata','West Bengal',1,22.57,88.36,10),('Patna','Bihar',3,25.59,85.14,6),
 ('Bhubaneswar','Odisha',2,20.30,85.82,5)]
used = set(); out = []
for city, state, tier, la, lo, n in cities:
    pc['d'] = hav(la, lo, pc.lat.values, pc.lon.values)
    same = pc.state.str.upper().str.replace('&', 'AND') == state.upper()
    for kind, lo_km, hi_km, k, t in (('urban', 0, 15 if tier > 1 else 20, n, tier), ('rural', 20, 60, 2, 4)):
        cand = pc[same & pc.d.between(lo_km, hi_km) & ~pc.Pincode.isin(used)]
        while len(cand) < k:
            hi_km += 5; cand = pc[same & pc.d.between(lo_km, hi_km) & ~pc.Pincode.isin(used)]
        pick = cand.sample(k, random_state=int(rng.integers(1e6)))
        for r in pick.itertuples():
            used.add(r.Pincode)
            out.append(dict(pincode=r.Pincode, city=city, district=r.district.title(), state=r.state.title(), city_tier=t,
                            lat=round(r.lat, 6), lon=round(r.lon, 6), kind=kind, km_from_city_centre=round(r.d, 1)))
res = pd.DataFrame(out)
res.to_csv('real/pincodes_real.csv', index=False)
print(len(res), 'pincodes,', res.pincode.is_unique)
print(res.groupby('city', sort=False).agg(n=('pincode', 'size'), districts=('district', lambda s: ', '.join(sorted(set(s))[:3])), max_km=('km_from_city_centre', 'max')).to_string())
