CELLS = [
("md", """# 05 · Pricing: what is a used school book worth?

Sellers need a fair suggested price, and the impact model needs a realistic used-to-new price ratio. This notebook:
1. Cleans the market data collected on 29 Nov 2026 (Jiji, ong.ng, Tonaton, Chap, publisher and bookshop catalogues in Nigeria, Ghana and Kenya)
2. Measures the **residual value** of a used book in good condition (used price ÷ new price)
3. Sets a **transparent pricing rule** (`src/pricing.py`) used by the app, and back-tests it
4. Exports reference new prices per country for the impact model

**Why a rule and not a trained model (yet):** the collected sample has 11 verified used prices and 19 new retail prices, but no title with both a used and a new price. A model trained on that would learn noise. The rule below is calibrated on the evidence we have, and the app is designed to log matched used and new prices from day one so a gradient-boosting model can replace it once roughly 150 matched pairs exist."""),

("code", """import sys, os, re
sys.path.insert(0, os.path.abspath('../src'))
import numpy as np, pandas as pd
import matplotlib.pyplot as plt
import viz, pricing
viz.apply()
raw = pd.read_csv('../data/collected/textbook_market_raw.csv')
print(raw.shape); raw.record_status.value_counts().to_frame('rows')"""),

("md", "## 1. Clean and classify\n- **Category records** show an asking price only in the notes, and the condition can't be tied to a title. On those pages about 350 of 351 ads were brand-new, so they're treated as **new asking prices**.\n- Tertiary, professional and non-school titles (IELTS, nursing, general grammar) are excluded.\n- Levels are mapped to bands: pre-primary, primary, junior secondary, senior secondary, exam prep."),

("code", """df = raw.copy()
def note_price(s):
    m = re.search(r'(?:₦|GH₵|KSh)\\s?([\\d,]+)', str(s))
    return float(m.group(1).replace(',', '')) if m else np.nan
cat = df.record_status == 'marketplace_category_record'
df.loc[cat, 'new_price_lcu'] = df.loc[cat, 'notes'].map(note_price)
df['price_type'] = np.select(
    [df.record_status.isin(['used_individual_price', 'used_individual_listing']), df.record_status == 'new_retail_reference', cat],
    ['used', 'new_retail', 'new_asking'], default='excluded')

def band(level, title):
    t = f'{level} {title}'.lower()
    if any(k in t for k in ['tertiary', 'professional', 'ielts', 'midwi', 'anatomy']): return 'non-school'
    if any(k in t for k in ['jamb', 'utme', 'ssce', 'exam']): return 'exam prep'
    if any(k in t for k in ['nursery', 'kg ', 'kg1', 'toddler', 'pre-school']): return 'pre-primary'
    if any(k in t for k in ['sss', 'shs', 'senior', 'igcse', 'ap ', 'ss1', 'year 10']): return 'senior secondary'
    if any(k in t for k in ['jss', 'jhs', 'basic 7', 'basic 8', 'basic 9', 'year 7', 'grade 7', 'grade 8', 'grade 9']): return 'junior secondary'
    if any(k in t for k in ['primary', 'basic ', 'grade', 'p4', 'book 3']): return 'primary'
    return 'secondary (unspecified)' if 'secondary' in t or 'school' in t else 'unspecified'
df['band'] = [band(l, t) for l, t in zip(df.level.fillna(''), df.title.fillna(''))]
df.loc[df.band == 'non-school', 'price_type'] = 'excluded'
df.loc[df.record_status.isin(['nonqualifying_book_ad', 'bundle_nonqualifying']), 'price_type'] = 'excluded'
df['intl_curriculum'] = df.title.str.contains('Cambridge|Collins|IGCSE|Edexcel|Campbell', case=False)
df['price_lcu'] = np.where(df.price_type == 'used', df.used_price_lcu, df.new_price_lcu)
clean = df[df.price_type != 'excluded'].copy()
clean.to_csv('../data/processed/textbook_prices_clean.csv', index=False)
pd.crosstab([clean.country, clean.band], clean.price_type)"""),

("md", "## 2. Residual value of a used book in good condition\nThe cleanest comparison is **Nigeria, local-curriculum secondary books**: 8 used prices from one Abuja seller against new prices from the Evans e-store and school-level marketplace asking prices. International-curriculum titles (Cambridge, Collins) are excluded because they cost 5–10× more."),

("code", """ng = clean[(clean.country == 'Nigeria') & ~clean.intl_curriculum]
sec_bands = ['junior secondary', 'senior secondary', 'secondary (unspecified)', 'exam prep']
used = ng[(ng.price_type == 'used') & ng.band.isin(sec_bands + ['unspecified'])].price_lcu
new_sec = ng[(ng.price_type != 'used') & ng.band.isin(sec_bands)].price_lcu
new_all = ng[(ng.price_type != 'used')].price_lcu
residual_good = used.median() / new_sec.median()
# Bootstrap a confidence interval for the ratio of medians
rng = np.random.default_rng(1)
boot = [np.median(rng.choice(used, len(used))) / np.median(rng.choice(new_sec, len(new_sec))) for _ in range(5000)]
lo, hi = np.percentile(boot, [5, 95])
print(f"Used (good condition), n={len(used)}: median ₦{used.median():,.0f}  (range ₦{used.min():,.0f}–₦{used.max():,.0f})")
print(f"New, secondary local curriculum, n={len(new_sec)}: median ₦{new_sec.median():,.0f}  (range ₦{new_sec.min():,.0f}–₦{new_sec.max():,.0f})")
print(f"Residual value (good condition) = {residual_good:.2f}   90% bootstrap interval {lo:.2f}–{hi:.2f}")
print(f"Rule uses RESIDUAL['good'] = {pricing.RESIDUAL['good']}")"""),

("code", """fig, ax = plt.subplots(figsize=(9, 3.8))
groups = [('Used, good condition', used, viz.SECOND), ('New, secondary', new_sec, viz.HIGHLIGHT)]
for i, (lab, vals, col) in enumerate(groups):
    ax.scatter(vals, np.full(len(vals), i) + rng.uniform(-0.12, 0.12, len(vals)), s=60, color=col, edgecolor='white', linewidth=1.5, zorder=3)
    ax.plot([vals.median()] * 2, [i - 0.28, i + 0.28], color=viz.TEXT, lw=2.5)
    ax.text(vals.median(), i + 0.34, f'median ₦{vals.median():,.0f}', ha='center', fontsize=9, color=viz.TEXT)
ax.set_yticks([0, 1], [g[0] for g in groups]); ax.set_ylim(-0.6, 1.7)
ax.grid(axis='y', visible=False); ax.set_xlabel('Price per book (₦)')
ax.set_title(f'A used school book in good condition sells for about {residual_good*100:.0f}% of the new price')
viz.subtitle(ax, 'Nigeria, local-curriculum secondary titles; marketplace and publisher prices collected 29 Nov 2026')
viz.source(fig, 'Jiji.ng, ong.ng, Evans e-store; Passdown market scan (small sample: treat as indicative)')
viz.save(fig, '15_used_vs_new_price')"""),

("md", "## 3. The pricing rule\n`suggested = new price × residual(condition) × age factor × list factor × demand factor`\n\n| Component | Value | Basis |\n|---|---|---|\n| Residual: good | 0.65 | Observed 0.62 (90% bootstrap interval 0.41–0.78); 0.65 sits inside the interval and matches the 'like new' wording of most listings |\n| Residual: new / fair / poor | 0.85 / 0.45 / 0.25 | Assumed steps of ±0.20 around 'good'; re-estimate in pilot |\n| Age factor | −5% per year, floor 0.6 | Older editions sell for less |\n| Off a school list | × 0.25 | Only swap or donate value |\n| Demand factor | 0.8–1.2 | Raised just before term starts (from the app's demand data) |\n\nThe seller sees a suggested price and a ±15% range."),

("code", """examples = pd.DataFrame([
    dict(book='New General Mathematics SSS1', new_price=5000, condition='good', years_old=1, on_list=True),
    dict(book='New General Mathematics SSS1', new_price=5000, condition='fair', years_old=3, on_list=True),
    dict(book='Basic Science JSS2', new_price=4500, condition='new', years_old=0, on_list=True),
    dict(book='Old-edition English JSS1', new_price=4000, condition='good', years_old=6, on_list=False),
])
examples[['low', 'suggested', 'high']] = [pricing.suggest_price(r.new_price, r.condition, r.years_old, r.on_list) for r in examples.itertuples()]
examples"""),

("md", "## 4. Back-test on the observed used listings\nFor each verified used listing, predict its price from the **median new price for the same country and band** (the information the app would have), then compare with the actual asking price. The sample is very small, so this checks that the rule is roughly right, not how accurate it is."),

("code", """ref = clean[clean.price_type != 'used'].groupby(['country', 'intl_curriculum', 'band']).price_lcu.median()
ref_c = clean[clean.price_type != 'used'].groupby(['country', 'intl_curriculum']).price_lcu.median()
rows = []
for r in clean[clean.price_type == 'used'].itertuples():
    b = r.band if r.band in sec_bands else 'senior secondary'
    new_ref = ref.get((r.country, r.intl_curriculum, b), ref_c.get((r.country, r.intl_curriculum), np.nan))
    if np.isnan(new_ref):
        continue
    rows.append(dict(country=r.country, title=r.title, actual=r.price_lcu, new_ref=new_ref,
                     predicted=pricing.suggest_price(new_ref, r.condition)[1]))
bt = pd.DataFrame(rows)
bt['abs_pct_error'] = (bt.predicted - bt.actual).abs() / bt.actual * 100
print(f"Back-test on {len(bt)} listings with a reference new price: median absolute error {bt.abs_pct_error.median():.0f}%")
print("(Kenya listings have no Kenyan new price in the sample, so they are skipped.)")
bt.round(0)"""),

("md", "## 5. Reference new prices for the impact model\nThe median local-curriculum new price per book, converted to US dollars at the 2024 official exchange rate. Countries without collected prices use the **mean of the observed countries in USD**, flagged as an assumption."),

("code", """snap = pd.read_csv('../data/processed/snapshot_country_latest.csv').set_index('iso3')
iso = {'Nigeria': 'NGA', 'Ghana': 'GHA', 'Kenya': 'KEN'}
newp = clean[(clean.price_type != 'used') & ~clean.intl_curriculum].groupby('country').price_lcu.agg(['median', 'count'])
newp['iso3'] = newp.index.map(iso)
newp['fx_lcu_per_usd'] = newp.iso3.map(snap.fx_lcu_per_usd)
newp['median_new_usd'] = newp['median'] / newp.fx_lcu_per_usd
default_usd = newp.median_new_usd.mean()
newp.to_csv('../data/processed/reference_new_prices.csv')
pd.Series({'residual_good': pricing.RESIDUAL['good'], 'observed_residual_good': round(residual_good, 3),
           'default_new_price_usd': round(default_usd, 2)}).to_csv('../data/processed/pricing_parameters.csv')
print(f"Default new price per book for countries without data: ${default_usd:.2f}")
newp.round(2)"""),

("md", """## Limitations and next steps
- **Small sample.** 8 Nigerian used prices from a single seller, and no title with matched used and new prices. Treat 0.65 as an indicative calibration, not an estimate.
- **Category asking prices** are treated as new prices because nearly all ads on those pages were brand-new.
- **From the pilot:** every Passdown listing records the title, edition, condition, asking price, final sale price, and the school's current new price. Once about 150 matched pairs exist, train a gradient-boosting model on condition, age, list status, subject, band, city and weeks to term start, and replace the rule if it lowers the back-test error."""),
]
