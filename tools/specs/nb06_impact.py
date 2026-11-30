CELLS = [
("md", """# 06 · Impact assessment

What changes if families in the launch markets pass on their school books through Passdown instead of buying new and discarding the old?

**Metrics**
| Type | Metric |
|---|---|
| Economic | Household money saved per year (USD and local currency); savings per child over a full school career; student-years of materials funded |
| Environmental | New books avoided; paper kept in use (tonnes); CO₂e avoided (tonnes) |
| Operational | Reuse transactions; share completed through swaps; platform fee revenue (sustainability of the model) |

**Method:** a transparent parameter model, run for the Tier 1 and Tier 2 markets from notebook 03 at three adoption levels, with a Monte Carlo simulation over the uncertain parameters. Every assumption is listed below and can be changed in the app's impact simulator."""),

("code", """import sys, os
sys.path.insert(0, os.path.abspath('../src'))
import numpy as np, pandas as pd
import matplotlib.pyplot as plt
import viz
viz.apply()
mp = pd.read_csv('../data/processed/market_priority.csv', index_col=0)
snap = pd.read_csv('../data/processed/snapshot_country_latest.csv').set_index('iso3')
prices = pd.read_csv('../data/processed/reference_new_prices.csv').set_index('iso3')
pp = pd.read_csv('../data/processed/pricing_parameters.csv', index_col=0).iloc[:, 0]
mk = mp[mp.tier <= 2].join(snap[['pupils_primary']])
mk['students'] = mk[['pupils_primary', 'pupils_secondary']].sum(axis=1, min_count=1)
mk = mk[mk.students.notna()]
mk['new_price_usd'] = prices.median_new_usd.reindex(mk.index).fillna(pp['default_new_price_usd'])
mk['price_source'] = np.where(mk.index.isin(prices.index), 'collected', 'default (mean of collected, USD)')
print(f"{len(mk)} Tier 1–2 markets with enrolment data; {mk.students.sum()/1e6:.1f}M primary + secondary pupils")
mk[['entity', 'tier', 'students', 'new_price_usd', 'price_source']].round(2)"""),

("md", """## 1. Assumptions
| Parameter | Low | Central | High | Basis |
|---|---|---|---|---|
| Books per student per year | 6 | 8 | 12 | Typical local school book lists; confirm with pilot school lists |
| Share of books reused (find a second family) | 0.40 | 0.60 | 0.75 | Assumption; depends on list stability |
| Displacement (reused book replaces a new purchase) | 0.60 | 0.80 | 0.90 | Some buyers would otherwise have gone without |
| Used price ÷ new price | 0.55 | 0.65 | 0.75 | Notebook 05: observed 0.62 (0.41–0.78) |
| Platform fee on used sales | – | 5% | – | Business model |
| Swap share of transactions | 0.15 | 0.25 | 0.35 | Assumption, checked against the swap-matching simulation |
| Textbook weight (kg) | 0.25 | 0.40 | 0.60 | Assumption for softcover school texts |
| CO₂e per kg of book | 2.4 | 2.4 | 2.4 | Pihkola et al. (2010), VTT Research Notes 2560: about 1.2 kg CO₂e for a 500 g book, raw materials to retailer warehouse |
| Adoption (share of pupils' families) | 1% | 5% | 10% | Scenarios |"""),

("code", """P = {  # (low, central, high)
    'books_per_student': (6, 8, 12), 'reuse_rate': (0.40, 0.60, 0.75), 'displacement': (0.60, 0.80, 0.90),
    'used_ratio': (0.55, 0.65, 0.75), 'fee': (0.05, 0.05, 0.05), 'swap_share': (0.15, 0.25, 0.35),
    'book_kg': (0.25, 0.40, 0.60), 'co2_per_kg': (2.4, 2.4, 2.4),
}
C = {k: v[1] for k, v in P.items()}
ADOPTION = {'Low (1%)': 0.01, 'Central (5%)': 0.05, 'High (10%)': 0.10}

def impact(students, price_usd, adoption, p=C):
    users = students * adoption
    reused = users * p['books_per_student'] * p['reuse_rate']          # books changing hands per year
    avoided = reused * p['displacement']                                 # new books not printed
    sold = reused * (1 - p['swap_share'])
    return dict(
        families_reached=users, books_reused=reused, new_books_avoided=avoided,
        household_savings_usd=avoided * price_usd - sold * price_usd * p['used_ratio'] * p['fee'],
        paper_t=avoided * p['book_kg'] / 1000, co2_t=avoided * p['book_kg'] * p['co2_per_kg'] / 1000,
        swaps=reused * p['swap_share'], platform_revenue_usd=sold * price_usd * p['used_ratio'] * p['fee'],
        student_years_funded=avoided * price_usd / (p['books_per_student'] * price_usd),
    )

rows = []
for iso, r in mk.iterrows():
    for scen, a in ADOPTION.items():
        rows.append(dict(iso3=iso, entity=r.entity, tier=r.tier, scenario=scen, **impact(r.students, r.new_price_usd, a)))
res = pd.DataFrame(rows)
res['household_savings_lcu'] = res.household_savings_usd * res.iso3.map(mk.fx_lcu_per_usd)
res.to_csv('../data/processed/impact_by_country.csv', index=False)
tot = res.groupby(['tier', 'scenario'])[['families_reached', 'new_books_avoided', 'household_savings_usd', 'paper_t', 'co2_t', 'platform_revenue_usd']].sum()
tot.div(pd.Series([1e6, 1e6, 1e6, 1, 1, 1e6], index=tot.columns)).round(2).rename(columns={'families_reached': 'pupils reached (M)', 'new_books_avoided': 'books avoided (M)',
    'household_savings_usd': 'savings ($M)', 'paper_t': 'paper (t)', 'co2_t': 'CO2e (t)', 'platform_revenue_usd': 'revenue ($M)'})"""),

("md", "## 2. Tier 1 markets, central scenario (5% adoption)"),

("code", """t1 = res[(res.tier == 1) & (res.scenario == 'Central (5%)')].set_index('entity')
fig, axes = plt.subplots(1, 2, figsize=(11, 3.6))
for ax, col, lab, fmt in [(axes[0], 'household_savings_usd', 'Household savings per year (US$ millions)', lambda v: f'${v/1e6:.1f}M'),
                          (axes[1], 'co2_t', 'CO₂e avoided per year (tonnes)', lambda v: f'{v:,.0f} t')]:
    d = t1[col].sort_values()
    ax.barh(d.index, d.values, color=viz.HIGHLIGHT, height=0.6, edgecolor='white')
    for i, v in enumerate(d.values):
        ax.text(v, i, '  ' + fmt(v), va='center', fontsize=9)
    ax.set_xlim(0, d.max() * 1.35); ax.grid(axis='y', visible=False); ax.set_xlabel(lab); ax.set_xticks([])
    ax.spines['bottom'].set_visible(False)
axes[0].set_title('Tier 1 launch markets at 5% adoption')
viz.subtitle(axes[0], 'Central assumptions; primary + secondary pupils')
viz.source(fig, 'Passdown impact model (notebook 06); enrolment from World Bank WDI')
viz.save(fig, '16_tier1_impact')
print(f"Tier 1, 5% adoption: {t1.families_reached.sum()/1e6:.2f}M pupils reached, {t1.new_books_avoided.sum()/1e6:.1f}M new books avoided, "
      f"${t1.household_savings_usd.sum()/1e6:.1f}M saved, {t1.paper_t.sum():,.0f} t paper, {t1.co2_t.sum():,.0f} t CO2e per year")"""),

("md", "## 3. Uncertainty: Monte Carlo over the assumptions\nEach uncertain parameter is drawn from a triangular distribution (low, central, high), 10,000 times, for Tier 1 at 5% adoption."),

("code", """rng = np.random.default_rng(7)
n = 10_000
draws = {k: rng.triangular(lo, c, hi, n) if lo < hi else np.full(n, c) for k, (lo, c, hi) in P.items()}
sim = {'household_savings_usd': np.zeros(n), 'co2_t': np.zeros(n), 'new_books_avoided': np.zeros(n)}
for iso, r in mk[mk.tier == 1].iterrows():
    out = impact(r.students, r.new_price_usd, 0.05, draws)
    for k in sim:
        sim[k] += out[k]
mc = pd.DataFrame({k: np.percentile(v, [5, 50, 95]) for k, v in sim.items()}, index=['P5', 'median', 'P95'])

fig, axes = plt.subplots(1, 2, figsize=(11, 3.4))
for ax, k, lab, scale, unit in [(axes[0], 'household_savings_usd', 'Household savings (US$ millions / year)', 1e6, '$M'),
                                (axes[1], 'co2_t', 'CO₂e avoided (tonnes / year)', 1, 't')]:
    v = sim[k] / scale
    ax.hist(v, bins=60, color=viz.HIGHLIGHT, alpha=0.85, edgecolor='white', linewidth=0.3)
    for q, ls in [(5, ':'), (50, '-'), (95, ':')]:
        x = np.percentile(v, q); ax.axvline(x, color=viz.TEXT, lw=1.2, ls=ls)
        ax.text(x, ax.get_ylim()[1] * 0.95, f' P{q}\\n {x:,.1f}' if scale > 1 else f' P{q}\\n {x:,.0f}', fontsize=8, va='top')
    ax.set_xlabel(lab); ax.set_yticks([]); ax.grid(False); ax.spines['left'].set_visible(False)
axes[0].set_title('Range of outcomes, Tier 1 at 5% adoption')
viz.subtitle(axes[0], '10,000 simulations over uncertain assumptions; dotted = 90% interval')
viz.source(fig, 'Passdown impact model, Monte Carlo')
viz.save(fig, '17_impact_uncertainty')
mc.T.div(pd.Series([1e6, 1, 1e6], index=mc.columns), axis=0).round(2).rename(index={'household_savings_usd': 'savings ($M)', 'co2_t': 'CO2e (t)', 'new_books_avoided': 'books avoided (M)'})"""),

("md", "## 4. One family's journey through school\nA Nigerian child from Primary 1 to SSS3 (12 years), 8 books a year at the median collected new price. **Without Passdown:** buy everything new and discard it. **With Passdown:** buy 60% of the list used at 65% of the new price, and sell 60% of the finished books each year at 65% (less the 5% fee)."),

("code", """price = prices.loc['NGA', 'median']; books = C['books_per_student']; avail = sell = C['reuse_rate']; ratio = C['used_ratio']; fee = C['fee']
years = np.arange(1, 13)
without = np.cumsum(np.full(12, books * price))
buy = books * (avail * ratio * price + (1 - avail) * price)
resale = books * sell * ratio * price * (1 - fee)
with_ = np.cumsum(np.full(12, buy) - np.r_[np.full(11, resale), resale])  # books from the final year can also be resold
saving = without[-1] - with_[-1]
fig, ax = plt.subplots(figsize=(9, 4))
ax.plot(years, without / 1e3, color=viz.MUTED, lw=2.5, label='Buy new, discard')
ax.plot(years, with_ / 1e3, color=viz.HIGHLIGHT, lw=2.5, label='Passdown: buy used, sell on')
ax.fill_between(years, with_ / 1e3, without / 1e3, color=viz.HIGHLIGHT, alpha=0.08)
ax.annotate(f'₦{without[-1]/1e3:,.0f}k', (12, without[-1] / 1e3), xytext=(6, 0), textcoords='offset points', va='center', color=viz.TEXT_2)
ax.annotate(f'₦{with_[-1]/1e3:,.0f}k', (12, with_[-1] / 1e3), xytext=(6, 0), textcoords='offset points', va='center', fontweight='bold')
ax.text(7.5, (with_[6] + without[6]) / 2e3, f'saves ₦{saving/1e3:,.0f}k ({saving/without[-1]*100:.0f}%)', ha='center', color=viz.TEXT)
ax.set_xticks(years, ['P1', 'P2', 'P3', 'P4', 'P5', 'P6', 'JSS1', 'JSS2', 'JSS3', 'SSS1', 'SSS2', 'SSS3'])
ax.set_xlim(0.7, 13); ax.set_ylim(0); ax.set_ylabel('Cumulative spend on books (₦ thousands)'); ax.legend(loc='upper left')
ax.set_title(f'Passdown cuts a Nigerian family\\'s book costs by about {saving/without[-1]*100:.0f}% over 12 years')
viz.subtitle(ax, f'One child, {books} books per year at ₦{price:,.0f} each (median collected new price); central assumptions')
viz.source(fig, 'Passdown impact model; prices from Passdown market scan, 29 Nov 2026')
viz.save(fig, '18_family_journey_ngn')
print(f"Without: ₦{without[-1]:,.0f}   With Passdown: ₦{with_[-1]:,.0f}   Saving: ₦{saving:,.0f} ({saving/without[-1]*100:.0f}%)")"""),

("md", "## 5. Headline impact numbers for the slides"),

("code", """allc = res[res.scenario == 'Central (5%)']
t1c = allc[allc.tier == 1]
head = pd.DataFrame([
    ('Tier 1 markets', ', '.join(t1c.entity)),
    ('Pupils whose families use Passdown (Tier 1, 5% adoption)', f"{t1c.families_reached.sum()/1e6:.2f} million"),
    ('New books avoided per year (Tier 1)', f"{t1c.new_books_avoided.sum()/1e6:.1f} million  (90% range {mc.loc['P5','new_books_avoided']/1e6:.1f}–{mc.loc['P95','new_books_avoided']/1e6:.1f}M)"),
    ('Household savings per year (Tier 1)', f"${t1c.household_savings_usd.sum()/1e6:.1f}M  (90% range ${mc.loc['P5','household_savings_usd']/1e6:.1f}–{mc.loc['P95','household_savings_usd']/1e6:.1f}M)"),
    ('CO₂e avoided per year (Tier 1)', f"{t1c.co2_t.sum():,.0f} t  (90% range {mc.loc['P5','co2_t']:,.0f}–{mc.loc['P95','co2_t']:,.0f} t)"),
    ('Paper kept in use per year (Tier 1)', f"{t1c.paper_t.sum():,.0f} t"),
    ('Student-years of books funded by savings (Tier 1)', f"{t1c.student_years_funded.sum()/1e6:.2f} million"),
    ('Platform fee revenue per year (Tier 1)', f"${t1c.platform_revenue_usd.sum()/1e6:.2f}M"),
    ('All Tier 1–2 markets, 5% adoption: savings / CO₂e', f"${allc.household_savings_usd.sum()/1e6:.1f}M / {allc.co2_t.sum():,.0f} t per year"),
    ('Nigerian family, P1–SSS3', f"saves ₦{saving:,.0f} ({saving/without[-1]*100:.0f}%)"),
], columns=['metric', 'value'])
head.to_csv('../reports/impact_headlines.csv', index=False)
head"""),

("md", """## Caveats
- **Results scale linearly with adoption.** 5% is a planning scenario, not a forecast.
- **Carbon** uses a single European life-cycle estimate (Pihkola et al., 2010) covering raw materials to the retailer's warehouse. Books printed or shipped in or to Africa may differ, and end-of-life emissions are excluded, so the figure is likely conservative.
- **Prices:** only Nigeria and Ghana have collected prices; other countries use their USD average.
- **Not claimed:** that lower costs keep a specific number of children in school. The data shows cost is a barrier, but this model doesn't estimate a causal effect on enrolment. "Student-years funded" is an accounting equivalent: savings divided by a year's book list."""),
]
