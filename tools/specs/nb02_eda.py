CELLS = [
("md", """# 02 · Exploratory data analysis

**The question:** where is basic education failing to turn into completed, quality schooling, and what does that mean for the materials families pay for?

The analysis builds the problem case for Passdown in five steps:
1. **Long-run access:** how far formal education has spread, and where it lags
2. **Out-of-school children:** the regional trend, and why Sub-Saharan Africa is the focus
3. **The primary-to-secondary drop:** where children fall out between levels
4. **Gender:** where girls or boys are behind at secondary level
5. **Learning quality:** years in school that don't produce learning

Inputs come from `01_cleaning.ipynb`. All figures are saved to `reports/figures/` for the slides."""),

("code", """import sys, os
sys.path.insert(0, os.path.abspath('../src'))
import numpy as np, pandas as pd
import matplotlib.pyplot as plt
import viz
from regions import SHORT
viz.apply()

P = '../data/processed'
panel = pd.read_csv(f'{P}/panel_country_year.csv')
snap = pd.read_csv(f'{P}/snapshot_country_latest.csv').set_index('iso3')
oosc_r = pd.read_csv(f'{P}/oosc_regions.csv')
basic_h = pd.read_csv(f'{P}/basic_edu_regions_history.csv')
SSA = 'Sub-Saharan Africa'
findings = {}   # headline numbers collected for the summary
print(panel.shape, snap.shape)"""),

("md", "## 1. Long-run access to formal education\nThe share of the population with no formal education, by world region, 1870–2020."),

("code", """h = basic_h[basic_h.year >= 1870].pivot(index='year', columns='entity', values='no_formal_edu_pct')
focus = 'Sub-Sahara Africa (OECD)'
fig, ax = plt.subplots(figsize=(9, 4.8))
for col in h.columns:
    if col in (focus, 'World'):
        continue
    ax.plot(h.index, h[col], color=viz.MUTED, lw=1.2)
ax.plot(h.index, h['World'], color=viz.TEXT_2, lw=2, ls='--')
ax.plot(h.index, h[focus], color=viz.HIGHLIGHT, lw=2.5)
# regional series end in 2010; World continues to 2020
ssa_last, w_last = h[focus].dropna(), h['World'].dropna()
ax.annotate(f"Sub-Saharan Africa {ssa_last.iloc[-1]:.0f}% ({ssa_last.index[-1]})", (ssa_last.index[-1], ssa_last.iloc[-1]), xytext=(6, 0),
            textcoords='offset points', va='center', color=viz.TEXT, fontweight='bold')
ax.annotate(f"World {w_last.iloc[-1]:.0f}% ({w_last.index[-1]})", (w_last.index[-1], w_last.iloc[-1]), xytext=(6, 0),
            textcoords='offset points', va='center', color=viz.TEXT_2)
ax.text(1872, 8, 'Grey lines: other world regions', color=viz.TEXT_2, fontsize=8)
ax.set_ylim(0, 100); ax.set_xlim(1870, 2040)
ax.set_ylabel('% of population with no formal education')
ax.set_title('Formal education has spread worldwide, but Sub-Saharan Africa still lags')
viz.subtitle(ax, 'Share of population with no formal education; regional series to 2010, world to 2020')
viz.source(fig, 'Our World in Data / OECD Clio-Infra regions (basic_edu_share.csv). The 2000–2010 rise in regional series reflects a change in underlying estimates.')
viz.save(fig, '01_no_formal_education_history')
findings['no_formal_edu_ssa_2010'] = ssa_last.iloc[-1]
findings['no_formal_edu_world_2020'] = w_last.iloc[-1]
# Country-level 2020 values give a current SSA figure (unweighted median)
findings['no_formal_edu_ssa_median_2020'] = snap.loc[snap.region == SSA, 'no_formal_edu_pct'].median()"""),

("code", """# Countries where the most people still have no formal education (2020)
top = snap[['entity', 'region', 'no_formal_edu_pct', 'no_formal_edu_change']].dropna().sort_values('no_formal_edu_pct', ascending=False)
print(f"Of the 20 countries with the highest share of people with no formal education, "
      f"{(top.head(20).region == SSA).sum()} are in Sub-Saharan Africa.")
top.head(10).round(1)"""),

("md", "## 2. Out-of-school children by region\nThe World Bank regional totals are complete for 1970–2019."),

("code", """r = oosc_r.pivot(index='year', columns='region', values='oosc_total') / 1e6
cross = r.index[(r[SSA] > r['South Asia'])].min()
fig, ax = plt.subplots(figsize=(9, 4.8))
for col in r.columns:
    if col in (SSA, 'South Asia', 'World'):
        continue
    ax.plot(r.index, r[col], color=viz.MUTED, lw=1.2)
ax.plot(r.index, r['South Asia'], color=viz.SECOND, lw=2)
ax.plot(r.index, r[SSA], color=viz.HIGHLIGHT, lw=2.5)
for col, color, w in [(SSA, viz.TEXT, 'bold'), ('South Asia', viz.TEXT, 'normal')]:
    ax.annotate(f"{col} {r[col].iloc[-1]:.0f}M", (r.index[-1], r[col].iloc[-1]), xytext=(6, 0),
                textcoords='offset points', va='center', color=color, fontweight=w)
ax.axvline(cross, color=viz.GRID, lw=1, zorder=0)
ax.annotate(f'{cross}: Sub-Saharan Africa\\novertakes South Asia', (cross, r.loc[cross, SSA]), xytext=(-150, 40),
            textcoords='offset points', color=viz.TEXT_2, fontsize=9, arrowprops=dict(arrowstyle='-', color=viz.TEXT_2, lw=0.8))
ax.text(1971, 2, 'Grey lines: other regions', color=viz.TEXT_2, fontsize=8)
ax.set_xlim(1970, 2026); ax.set_ylim(0)
ax.set_ylabel('Out-of-school children (millions)')
ax.set_title('Out-of-school numbers are rising only in Sub-Saharan Africa')
viz.subtitle(ax, 'Children, adolescents and youth of primary and secondary school age not in school')
viz.source(fig, 'UNESCO UIS via Our World in Data (out_of_school_children.csv)')
viz.save(fig, '02_oosc_by_region')

share = (r[SSA] / r['World'] * 100)
findings.update({'oosc_ssa_1970_m': r[SSA].loc[1970], 'oosc_ssa_2019_m': r[SSA].iloc[-1], 'oosc_world_2019_m': r['World'].iloc[-1],
                 'oosc_ssa_share_1970': share.loc[1970], 'oosc_ssa_share_2019': share.iloc[-1], 'oosc_crossover_year': int(cross),
                 'oosc_ssa_change_2000_2019_pct': (r[SSA].iloc[-1] / r[SSA].loc[2000] - 1) * 100,
                 'oosc_rest_change_2000_2019_pct': ((r['World'] - r[SSA]).iloc[-1] / (r['World'] - r[SSA]).loc[2000] - 1) * 100})
print(f"Sub-Saharan Africa share of world out-of-school children: {share.loc[1970]:.0f}% (1970) → {share.iloc[-1]:.0f}% (2019)")
print(f"Change 2000–2019: Sub-Saharan Africa {findings['oosc_ssa_change_2000_2019_pct']:+.0f}%, "
      f"rest of world {findings['oosc_rest_change_2000_2019_pct']:+.0f}%")"""),

("code", """fig, ax = plt.subplots(figsize=(9, 3.6))
ax.plot(share.index, share.values, color=viz.HIGHLIGHT)
ax.fill_between(share.index, share.values, color=viz.HIGHLIGHT, alpha=0.08)
for y in (1970, 2000, 2019):
    ax.plot(y, share.loc[y], 'o', ms=8, color=viz.HIGHLIGHT, mec='white', mew=2)
    ax.annotate(f'{share.loc[y]:.0f}%', (y, share.loc[y]), xytext=(0, 10), textcoords='offset points', ha='center', fontweight='bold')
ax.set_ylim(0, 50); ax.set_ylabel('% of world total')
ax.set_title("Sub-Saharan Africa's share of the world's out-of-school children")
viz.subtitle(ax, '1970–2019')
viz.source(fig, 'UNESCO UIS via Our World in Data')
viz.save(fig, '03_ssa_share_of_world_oosc')"""),

("code", """s = oosc_r[oosc_r.region == SSA].set_index('year')
fig, ax = plt.subplots(figsize=(9, 4))
ax.plot(s.index, s.oosc_f / 1e6, color=viz.FEMALE, label='Girls')
ax.plot(s.index, s.oosc_m / 1e6, color=viz.MALE, label='Boys')
for col, lab in [('oosc_f', 'Girls'), ('oosc_m', 'Boys')]:
    ax.annotate(f"{lab} {s[col].iloc[-1]/1e6:.0f}M", (s.index[-1], s[col].iloc[-1] / 1e6), xytext=(6, 0),
                textcoords='offset points', va='center')
ax.legend(loc='upper left'); ax.set_xlim(1970, 2025); ax.set_ylim(0)
ax.set_ylabel('Millions')
ax.set_title('In Sub-Saharan Africa, more girls than boys are out of school')
viz.subtitle(ax, 'Out-of-school children by gender, 1970–2019')
viz.source(fig, 'UNESCO UIS via Our World in Data')
viz.save(fig, '04_ssa_oosc_gender')
findings['oosc_ssa_female_share_2019'] = s.oosc_female_share.iloc[-1] * 100
print(f"Girls' share of out-of-school children in SSA: {s.oosc_female_share.loc[2000]*100:.1f}% (2000) → {s.oosc_female_share.iloc[-1]*100:.1f}% (2019)")"""),

("md", "## 3. The primary-to-secondary drop\nNet enrolment in primary versus secondary school **in the same year** (latest year since 2010). A large gap means many children who were in primary school are not in secondary school. Their families stop buying materials, and books from earlier grades go unused."),

("code", """d = snap[(snap.region == SSA) & snap.transition_drop.notna()].sort_values('transition_drop', ascending=True).tail(15)
fig, ax = plt.subplots(figsize=(9, 6))
y = np.arange(len(d))
ax.hlines(y, d.sec_ner_at_drop, d.pri_ner_at_drop, color=viz.GRID, lw=3, zorder=1)
ax.scatter(d.pri_ner_at_drop, y, s=60, color=viz.HIGHLIGHT, zorder=3, label='Primary', edgecolor='white', linewidth=1.5)
ax.scatter(d.sec_ner_at_drop, y, s=60, color=viz.SECOND, zorder=3, label='Secondary', edgecolor='white', linewidth=1.5)
for i, (_, row) in enumerate(d.iterrows()):
    ax.text(row.pri_ner_at_drop + 2, i, f"−{row.transition_drop:.0f} pts", va='center', fontsize=8.5, color=viz.TEXT_2)
ax.set_yticks(y, [f"{n} ({int(yr)})" for n, yr in zip(d.entity, d.transition_drop_year)])
ax.set_xlim(0, 125); ax.set_xlabel('Net enrolment rate (%)')
ax.grid(axis='y', visible=False)
ax.legend(loc='center right')
ax.set_title('Most children who start primary school never reach secondary')
viz.subtitle(ax, 'Net enrolment, primary vs secondary, same year: 15 largest drops in Sub-Saharan Africa')
viz.source(fig, 'UNESCO UIS via Our World in Data (gender_edu_gap.csv)')
viz.save(fig, '05_transition_drop_ssa')"""),

("code", """reg = snap[snap.transition_drop.notna() & (snap.region != 'Unclassified')]
order = reg.groupby('region').transition_drop.median().sort_values(ascending=False)
fig, ax = plt.subplots(figsize=(9, 4.2))
rng = np.random.default_rng(0)
for i, rg in enumerate(order.index):
    vals = reg.loc[reg.region == rg, 'transition_drop']
    color = viz.HIGHLIGHT if rg == SSA else viz.MUTED
    ax.scatter(vals, i + rng.uniform(-0.18, 0.18, len(vals)), s=22, color=color, alpha=0.85, edgecolor='white', linewidth=0.6)
    ax.plot([order[rg]] * 2, [i - 0.3, i + 0.3], color=viz.TEXT, lw=2)
    ax.text(order[rg] + 0.8, i + 0.32, f'median {order[rg]:.0f}', ha='left', va='center', fontsize=8, color=viz.TEXT_2)
ax.set_yticks(range(len(order)), [SHORT.get(x, x) for x in order.index]); ax.invert_yaxis()
ax.grid(axis='y', visible=False)
ax.set_xlabel('Primary minus secondary net enrolment (percentage points)')
ax.set_title('Sub-Saharan Africa has by far the largest primary-to-secondary drop')
viz.subtitle(ax, 'Each dot is a country (latest year since 2010); black bar = regional median')
viz.source(fig, 'UNESCO UIS via Our World in Data')
viz.save(fig, '06_transition_drop_by_region')
findings['drop_median_ssa'] = order[SSA]
findings['drop_median_other'] = reg.loc[reg.region != SSA, 'transition_drop'].median()
order.round(1).rename('median drop (pts)').to_frame()"""),

("md", "### Is the drop shrinking over time?\nTrend in the Sub-Saharan Africa median, using countries reporting in each five-year period."),

("code", """t = panel[(panel.region == SSA) & panel.transition_drop.notna() & (panel.year >= 2000)].copy()
t['period'] = (t.year // 5) * 5
trend = t.groupby('period').agg(median_drop=('transition_drop', 'median'), median_pri=('pri_ner', 'median'),
                                median_sec=('sec_ner', 'median'), countries=('iso3', 'nunique'))
fig, ax = plt.subplots(figsize=(9, 3.8))
ax.plot(trend.index, trend.median_pri, marker='o', ms=8, mec='white', mew=2, color=viz.HIGHLIGHT, label='Primary')
ax.plot(trend.index, trend.median_sec, marker='o', ms=8, mec='white', mew=2, color=viz.SECOND, label='Secondary')
ax.fill_between(trend.index, trend.median_sec, trend.median_pri, color=viz.MUTED, alpha=0.25)
ax.annotate(f'gap {trend.median_drop.iloc[-1]:.0f} pts', (trend.index[-1], (trend.median_pri.iloc[-1] + trend.median_sec.iloc[-1]) / 2),
            xytext=(8, 0), textcoords='offset points', va='center', color=viz.TEXT_2)
ax.legend(loc='upper left'); ax.set_ylim(0, 100); ax.set_ylabel('Median net enrolment (%)')
ax.set_title('Secondary enrolment is rising, but the gap with primary persists')
viz.subtitle(ax, 'Sub-Saharan Africa, median across reporting countries, 5-year periods')
viz.source(fig, 'UNESCO UIS via Our World in Data')
viz.save(fig, '07_ssa_drop_trend')
trend.round(1)"""),

("md", "## 4. Gender gaps at secondary level\nFemale minus male secondary net enrolment (percentage points). Negative values mean girls are behind."),

("code", """g = snap[(snap.region == SSA) & snap.sec_gender_gap.notna()].sort_values('sec_gender_gap')
fig, ax = plt.subplots(figsize=(9, 8))
colors = [viz.DIVERGING[0] if v < 0 else viz.DIVERGING[2] for v in g.sec_gender_gap]
ax.barh(g.entity, g.sec_gender_gap, color=colors, height=0.75, edgecolor='white', linewidth=1)
ax.axvline(0, color=viz.TEXT_2, lw=0.8)
ax.set_xlabel('◀ girls behind     Female minus male secondary net enrolment (percentage points)     boys behind ▶')
ax.grid(axis='y', visible=False); ax.tick_params(axis='y', labelsize=8)
ax.set_title('The secondary gender gap runs both ways across Sub-Saharan Africa')
viz.subtitle(ax, 'Latest year since 2010')
viz.source(fig, 'UNESCO UIS via Our World in Data')
viz.save(fig, '08_ssa_secondary_gender_gap')
n_girls_behind = int((g.sec_gender_gap < -2).sum()); n_boys_behind = int((g.sec_gender_gap > 2).sum())
findings.update({'gender_girls_behind_n': n_girls_behind, 'gender_boys_behind_n': n_boys_behind, 'gender_countries_n': len(g)})
print(f"Of {len(g)} SSA countries: girls behind by >2 pts in {n_girls_behind}, boys behind by >2 pts in {n_boys_behind}")"""),

("md", "## 5. Learning quality: schooling that doesn't produce learning\nLearning-Adjusted Years of School (LAYS) discount years in school by how much students actually learn. A country with 10 years of schooling but low test scores might have only 5 learning-adjusted years."),

("code", """lay = snap[snap.lays.notna() & (snap.region != 'Unclassified')]
order = lay.groupby('region').lays.median().sort_values()
fig, ax = plt.subplots(figsize=(9, 4.2))
for i, rg in enumerate(order.index):
    vals = lay.loc[lay.region == rg, 'lays']
    color = viz.HIGHLIGHT if rg == SSA else viz.MUTED
    ax.scatter(vals, i + rng.uniform(-0.18, 0.18, len(vals)), s=22, color=color, alpha=0.85, edgecolor='white', linewidth=0.6)
    ax.plot([order[rg]] * 2, [i - 0.3, i + 0.3], color=viz.TEXT, lw=2)
    ax.text(order[rg] + 0.1, i - 0.34, f'median {order[rg]:.1f}', ha='left', va='center', fontsize=8, color=viz.TEXT_2)
ax.set_yticks(range(len(order)), [SHORT.get(x, x) for x in order.index])
ax.grid(axis='y', visible=False); ax.set_xlim(0, 14)
ax.set_xlabel('Learning-adjusted years of school (latest)')
ax.set_title('A child in Sub-Saharan Africa gets about 5 years of real learning')
viz.subtitle(ax, 'Each dot is a country; black bar = regional median')
viz.source(fig, 'World Bank Human Capital Index via Our World in Data (learning_adjusted_years.csv)')
viz.save(fig, '09_lays_by_region')
findings['lays_median_ssa'] = order[SSA]; findings['lays_median_other'] = lay.loc[lay.region != SSA, 'lays'].median()
order.round(2).rename('median LAYS').to_frame()"""),

("code", """sc = snap[snap.lays.notna() & snap.sec_ner.notna()]
fig, ax = plt.subplots(figsize=(8, 5.2))
o = sc[sc.region != SSA]; a = sc[sc.region == SSA]
ax.scatter(o.sec_ner, o.lays, s=26, color=viz.MUTED, label='Other regions', edgecolor='white', linewidth=0.6)
ax.scatter(a.sec_ner, a.lays, s=40, color=viz.HIGHLIGHT, label=SSA, edgecolor='white', linewidth=1)
for iso in ['NGA', 'GHA', 'KEN', 'ETH', 'ZAF', 'NER', 'RWA', 'TZA']:
    if iso in a.index:
        ax.annotate(a.loc[iso, 'entity'], (a.loc[iso, 'sec_ner'], a.loc[iso, 'lays']), xytext=(5, 3), textcoords='offset points', fontsize=8)
r_all = sc[['sec_ner', 'lays']].corr().iloc[0, 1]
ax.set_xlabel('Secondary net enrolment (%)'); ax.set_ylabel('Learning-adjusted years of school')
ax.legend(loc='upper left')
ax.set_title('Countries that keep children in secondary school also get more learning')
viz.subtitle(ax, f'Latest values since 2010; correlation r = {r_all:.2f} (association, not causation)')
viz.source(fig, 'UNESCO UIS; World Bank HCI via Our World in Data')
viz.save(fig, '10_lays_vs_secondary_enrolment')
findings['corr_sec_ner_lays'] = r_all
print(f"Correlation between secondary enrolment and LAYS: r = {r_all:.2f} (n = {len(sc)})")"""),

("md", "## 6. How the indicators relate\nSpearman correlations across countries (latest values). Rank correlation is used because indicators are skewed and bounded."),

("code", """cols = {'pri_ner': 'Primary enrolment', 'sec_ner': 'Secondary enrolment', 'transition_drop': 'Primary→secondary drop',
        'sec_gender_gap': 'Secondary gender gap (F−M)', 'lays': 'Learning-adjusted years', 'no_formal_edu_pct': 'No formal education %',
        'oosc_female_share': 'Girls share of out-of-school'}
extra = {'internet_pct': 'Internet use %', 'gdp_per_capita_usd': 'GDP per capita', 'learning_gap_years': 'Learning gap (years)'}
cols.update({k: v for k, v in extra.items() if k in snap.columns})
cm = snap[list(cols)].rename(columns=cols).corr(method='spearman')
fig, ax = plt.subplots(figsize=(7.5, 6))
from matplotlib.colors import LinearSegmentedColormap
cmap = LinearSegmentedColormap.from_list('div', [viz.DIVERGING[0], viz.DIVERGING[1], viz.DIVERGING[2]])
mask = np.triu(np.ones_like(cm, dtype=bool), k=1)
im = ax.imshow(np.ma.masked_where(mask, cm), cmap=cmap, vmin=-1, vmax=1)
for i in range(len(cm)):
    for j in range(len(cm)):
        if not mask[i, j]:
            ax.text(j, i, f'{cm.iloc[i, j]:.2f}', ha='center', va='center', fontsize=8,
                    color='white' if abs(cm.iloc[i, j]) > 0.6 else viz.TEXT)
ax.set_xticks(range(len(cm)), cm.columns, rotation=45, ha='right', fontsize=8)
ax.set_yticks(range(len(cm)), cm.index, fontsize=8); ax.grid(False)
for s_ in ax.spines.values(): s_.set_visible(False)
fig.colorbar(im, ax=ax, shrink=0.7, label='Spearman correlation')
ax.set_title('How the education indicators move together')
viz.source(fig, 'Processed snapshot (latest values since 2010)', y=-0.16)
viz.save(fig, '11_correlation_matrix')"""),

("md", "## 7. Candidate launch markets (preview of the priority index)\nSub-Saharan Africa countries ranked by a simple need score: the average percentile rank of the primary-to-secondary drop, out-of-school count, and low learning. Notebook 03 adds readiness (internet, mobile money, cost) once World Bank data is added."),

("code", """m = snap[snap.region == SSA].copy()
m['need_drop'] = m.transition_drop.rank(pct=True)
m['need_oosc'] = m.oosc_total.rank(pct=True)
m['need_learning'] = (-m.lays).rank(pct=True)
m['need_score'] = m[['need_drop', 'need_oosc', 'need_learning']].mean(axis=1, skipna=True)
m['indicators_used'] = m[['need_drop', 'need_oosc', 'need_learning']].notna().sum(axis=1)
pre = m[m.indicators_used >= 2].sort_values('need_score', ascending=False)
pre[['entity', 'transition_drop', 'oosc_total', 'lays', 'need_score', 'indicators_used']].head(15).round(2)"""),

("md", "## 8. Headline findings"),

("code", """F = findings
summary = pd.DataFrame([
    ('Out-of-school children, Sub-Saharan Africa', f"{F['oosc_ssa_1970_m']:.1f}M (1970) → {F['oosc_ssa_2019_m']:.1f}M (2019)"),
    ("Share of the world's out-of-school children", f"{F['oosc_ssa_share_1970']:.0f}% (1970) → {F['oosc_ssa_share_2019']:.0f}% (2019)"),
    ('Change 2000–2019', f"SSA {F['oosc_ssa_change_2000_2019_pct']:+.0f}% vs rest of world {F['oosc_rest_change_2000_2019_pct']:+.0f}%"),
    ('Year SSA overtook South Asia', f"{F['oosc_crossover_year']}"),
    ('Girls share of out-of-school (SSA, 2019)', f"{F['oosc_ssa_female_share_2019']:.1f}%"),
    ('Median primary→secondary drop', f"SSA {F['drop_median_ssa']:.0f} pts vs other regions {F['drop_median_other']:.0f} pts"),
    ('Secondary gender gap > 2 pts (SSA)', f"girls behind in {F['gender_girls_behind_n']}, boys behind in {F['gender_boys_behind_n']} of {F['gender_countries_n']} countries"),
    ('Median learning-adjusted years', f"SSA {F['lays_median_ssa']:.1f} vs other regions {F['lays_median_other']:.1f}"),
    ('No formal education', f"SSA {F['no_formal_edu_ssa_2010']:.0f}% (2010, regional) / median country {F['no_formal_edu_ssa_median_2020']:.0f}% (2020) vs world {F['no_formal_edu_world_2020']:.0f}% (2020)"),
    ('Secondary enrolment vs learning', f"r = {F['corr_sec_ner_lays']:.2f}"),
], columns=['finding', 'value'])
summary.to_csv('../reports/eda_headline_findings.csv', index=False)
pd.Series(F).to_csv('../reports/eda_findings_raw.csv')
summary"""),

("md", """## What this means for Passdown

1. **The problem is concentrated in Sub-Saharan Africa and getting worse there.** It's the only region where out-of-school numbers rose, and it now holds the largest share of the world's out-of-school children. That's why the platform launches here.
2. **Children are lost at the move to secondary school.** This is exactly when material costs jump (more subjects, more books, uniforms). Every child who leaves is a family that stops buying, and their earlier-grade books are usually discarded rather than passed on.
3. **Families pay for schooling that delivers little learning.** With roughly 5 learning-adjusted years, each naira, cedi or shilling spent on materials buys less learning. Cutting the cost of materials frees money for what is left, and recirculating books keeps the paper and money already spent in use (SDG 12.2 and 12.5).
4. **Gender gaps vary by country.** The app's impact reporting should be split by gender, and the launch order should weigh countries where girls fall behind at secondary level.

**Next:** `03_priority_index.ipynb` combines need with readiness (internet, mobile money, household cost) to choose launch markets. `06_impact.ipynb` turns adoption assumptions into books reused, money saved and CO₂ avoided."""),
]
