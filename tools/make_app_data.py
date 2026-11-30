"""Build app/config/countries.json and the SYNTHETIC demo marketplace (data/synthetic/).

Run from repo root after notebooks 01–06:  python tools/make_app_data.py
"""
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.abspath("src"))
from pricing import suggest_price  # noqa: E402

P = "data/processed"
mp = pd.read_csv(f"{P}/market_priority.csv", index_col=0)
snap = pd.read_csv(f"{P}/snapshot_country_latest.csv").set_index("iso3")
prices = pd.read_csv(f"{P}/reference_new_prices.csv").set_index("iso3")
default_usd = float(pd.read_csv(f"{P}/pricing_parameters.csv", index_col=0).iloc[:, 0]["default_new_price_usd"])

CLASS_SYSTEMS = {
    "NGA": [f"Primary {i}" for i in range(1, 7)] + ["JSS1", "JSS2", "JSS3", "SSS1", "SSS2", "SSS3"],
    "GHA": [f"Basic {i}" for i in range(1, 7)] + ["JHS1", "JHS2", "JHS3", "SHS1", "SHS2", "SHS3"],
    "KEN": [f"Grade {i}" for i in range(1, 13)],
    "CMR": [f"Class {i}" for i in range(1, 7)] + ["Form 1", "Form 2", "Form 3", "Form 4", "Form 5", "Lower Sixth"],
    "BEN": ["CI", "CP", "CE1", "CE2", "CM1", "CM2", "6e", "5e", "4e", "3e", "2nde", "1ère"],
    "AGO": [f"{i}ª Classe" for i in range(1, 13)],
}
CURRENCY = {"NGA": ("NGN", "₦"), "GHA": ("GHS", "GH₵"), "KEN": ("KES", "KSh"), "CMR": ("XAF", "FCFA"),
            "BEN": ("XOF", "CFA"), "AGO": ("AOA", "Kz")}
CITIES = {"NGA": ["Lagos", "Abuja", "Kano", "Port Harcourt"], "GHA": ["Accra", "Kumasi"], "KEN": ["Nairobi", "Mombasa"],
          "CMR": ["Douala", "Yaoundé"], "BEN": ["Cotonou", "Porto-Novo"], "AGO": ["Luanda", "Huambo"]}

countries = {}
featured = list(mp[mp.tier == 1].index) + ["GHA", "KEN"]
for iso in featured:
    if iso not in snap.index:
        continue
    fx = float(snap.loc[iso, "fx_lcu_per_usd"])
    if iso in prices.index:
        new_lcu, src = float(prices.loc[iso, "median"]), "collected market prices (29 Nov 2026)"
    else:
        new_lcu, src = default_usd * fx, f"default ${default_usd:.2f} × exchange rate"
    row = mp.loc[iso] if iso in mp.index else None
    countries[iso] = {
        "name": snap.loc[iso, "entity"], "currency": CURRENCY.get(iso, ("USD", "$"))[0],
        "symbol": CURRENCY.get(iso, ("USD", "$"))[1], "fx_lcu_per_usd": fx,
        "classes": CLASS_SYSTEMS.get(iso, [f"Grade {i}" for i in range(1, 13)]),
        "cities": CITIES.get(iso, ["Capital"]), "median_new_book_price": round(new_lcu, -1), "price_source": src,
        "students": float(np.nansum([snap.loc[iso, "pupils_primary"], snap.loc[iso, "pupils_secondary"]])),
        "tier": int(row.tier) if row is not None else None,
        "market_type": row.market_type if row is not None else None,
        "playbook": row.playbook if row is not None else None,
        "need_score": round(float(row.need_score), 2) if row is not None else None,
        "readiness_score": round(float(row.readiness_score), 2) if row is not None else None,
        "internet_pct": round(float(snap.loc[iso, "internet_pct"]), 1),
        "oos_rate_lower_sec": None if pd.isna(snap.loc[iso, "oos_rate_lower_sec"]) else round(float(snap.loc[iso, "oos_rate_lower_sec"]), 1),
        "lays": None if pd.isna(snap.loc[iso, "lays"]) else round(float(snap.loc[iso, "lays"]), 2),
    }
os.makedirs("app/config", exist_ok=True)
with open("app/config/countries.json", "w") as f:
    json.dump(countries, f, indent=2, ensure_ascii=False)
print("countries.json:", ", ".join(f"{k} ({v['name']})" for k, v in countries.items()))

# ---------------- SYNTHETIC demo marketplace ----------------
rng = np.random.default_rng(2026)
SUBJECTS_PRI = ["Mathematics", "English", "Basic Science", "Social Studies", "Verbal Reasoning", "Quantitative Reasoning"]
SUBJECTS_SEC = ["Mathematics", "English", "Basic Science", "Social Studies", "Civic Education", "Agricultural Science",
                "Business Studies", "Computer Studies"]
CONDS = ["new", "good", "good", "good", "fair", "fair", "poor"]


def subjects(g):
    return SUBJECTS_PRI if g < 6 else SUBJECTS_SEC


families, listings = [], []
for iso in ["NGA", "GHA", "KEN"]:
    cfg = countries[iso]
    classes = cfg["classes"]
    for city in cfg["cities"][:2]:
        n = 120
        for i in range(n):
            fid = f"{iso}-{city[:3].upper()}-{i:03d}"
            kids = rng.choice([1, 2, 3], p=[0.5, 0.38, 0.12])
            grades = sorted(rng.choice(range(0, 11), size=kids, replace=False))
            has, wants = [], []
            for g in grades:
                for s in subjects(g):
                    if rng.random() < 0.7:          # still owns a usable copy
                        has.append(f"{s} – {classes[g]}")
                for s in subjects(g + 1):
                    if rng.random() < 0.75:         # would take a used copy
                        wants.append(f"{s} – {classes[g + 1]}")
            families.append({"family_id": fid, "country": iso, "city": city, "children": int(kids),
                             "classes_finished": "; ".join(classes[g] for g in grades),
                             "has": "|".join(has), "wants": "|".join(wants)})
            for t in has:
                cond = rng.choice(CONDS)
                low, sug, high = suggest_price(cfg["median_new_book_price"], cond, int(rng.integers(0, 5)))
                listings.append({"family_id": fid, "country": iso, "city": city, "title": t, "condition": cond,
                                 "asking_price": sug, "currency": cfg["currency"]})
os.makedirs("data/synthetic", exist_ok=True)
pd.DataFrame(families).to_csv("data/synthetic/families_SYNTHETIC.csv", index=False)
pd.DataFrame(listings).to_csv("data/synthetic/listings_SYNTHETIC.csv", index=False)
print(f"Synthetic: {len(families)} families, {len(listings)} listings (clearly labelled SYNTHETIC)")
