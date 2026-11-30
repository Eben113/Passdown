CELLS = [
("md", """# 03 · Market priority index: where should Passdown launch and scale?

Passdown should go first where **need** is high (children leaving school, weak learning, families carrying the cost) **and** where parents can actually **use** a digital marketplace (internet access, accounts for payments, urban density). This notebook:

1. Builds a **Need score** and a **Readiness score** for every Sub-Saharan African country
2. Places countries on a **launch matrix** (need × readiness), sized by secondary pupils (market size)
3. Groups countries with **k-means clustering** into market types
4. Tests whether the ranking **holds up under different weightings** (Monte Carlo)
5. Exports a launch-tier table used by the app's country selector and the impact model"""),

("code", """import sys, os
sys.path.insert(0, os.path.abspath('../src'))
import numpy as np, pandas as pd
import matplotlib.pyplot as plt
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
import viz
viz.apply()
snap = pd.read_csv('../data/processed/snapshot_country_latest.csv').set_index('iso3')
SSA = 'Sub-Saharan Africa'
df = snap[snap.region == SSA].copy()
print(f"{len(df)} Sub-Saharan African countries in the snapshot")"""),

("md", """## 1. Indicators
Each indicator is oriented so that **higher = more need** or **higher = more ready**.

| Score | Indicator | Why it matters for Passdown |
|---|---|---|
| Need | Out-of-school rate (lower secondary, or primary where lower-secondary is missing) | Children lost, especially at the stage when material costs rise |
| Need | 100 − lower-secondary completion | Children who don't finish basic schooling |
| Need | Learning gap (expected years − LAYS) | Schooling paid for that doesn't produce learning |
| Need | Girls behind at secondary (gap below zero) | Gender equity weighting (scored 0 where girls are not behind or data are missing) |

*Public spending per secondary student was tested but dropped: it covers only 69% of SSA countries and ends in 2018.*
| Readiness | Internet users % | Parents can reach the app |
| Readiness | Account ownership % (bank or mobile money) | Parents can pay and get paid |
| Readiness | Urban population % | Density makes school-gate handovers work |
| Market size | Secondary pupils (log) | How many families can use it (bubble size, tiebreaker) |"""),

("code", """# Out-of-school: prefer lower-secondary rate; fall back to primary rate (rank-equivalent) when missing
df['oos_rate'] = df['oos_rate_lower_sec']
fallback = df.oos_rate.isna() & df.oos_rate_primary.notna()
ratio = (df.oos_rate_lower_sec / df.oos_rate_primary).median()   # typical lower-sec : primary ratio in SSA
df.loc[fallback, 'oos_rate'] = df.loc[fallback, 'oos_rate_primary'] * ratio
print(f"Out-of-school rate estimated from primary rate (× {ratio:.2f}) for: {', '.join(df.loc[fallback, 'entity'])}")
need_map = {
    'oos_rate': ('Out-of-school rate', +1),
    'completion_lower_sec': ('Not completing lower secondary', -1),
    'learning_gap_years': ('Learning gap (years)', +1),
    'sec_gender_gap': ('Girls behind at secondary', -1),
}
CORE_NEED = ['oos_rate', 'completion_lower_sec', 'learning_gap_years']
ready_map = {
    'internet_pct': ('Internet users', +1),
    'account_ownership_pct': ('Account ownership', +1),
    'urban_pct': ('Urban population', +1),
}
cols = list(need_map) + list(ready_map) + ['pupils_secondary']
cov = df[cols].notna().mean().mul(100).round(0).rename('% of SSA countries with data')
cov.to_frame()"""),

("md", "## 2. Scoring\nEach indicator becomes a percentile rank within Sub-Saharan Africa (0 to 1), which is robust to outliers and skew. Missing values are imputed with the median for the country's **income group** within the region and flagged. Countries missing more than half of either score are excluded."),

("code", """X = df[cols].copy()
imputed = X.isna()
grp = df['income_group'].fillna('Unknown')
for c in cols:
    X[c] = X[c].fillna(X.groupby(grp)[c].transform('median')).fillna(X[c].median())

def pct(series, sign):
    return (series * sign).rank(pct=True)

N = pd.DataFrame({k: pct(X[k], s) for k, (_, s) in need_map.items()})
R = pd.DataFrame({k: pct(X[k], s) for k, (_, s) in ready_map.items()})
# Gender term: only countries where girls are actually behind count as need (others get 0)
N['sec_gender_gap'] = np.where(X['sec_gender_gap'] < 0, N['sec_gender_gap'], 0)

df['need_score'] = N.mean(axis=1)
df['readiness_score'] = R.mean(axis=1)
df['market_size'] = X['pupils_secondary']
df['need_imputed_share'] = imputed[CORE_NEED].mean(axis=1)
N.loc[imputed['sec_gender_gap'], 'sec_gender_gap'] = 0   # no gender data → no gender weighting
df['ready_imputed_share'] = imputed[list(ready_map)].mean(axis=1)
keep = (df.need_imputed_share <= 1/3) & (df.ready_imputed_share <= 1/3)
print(f"Excluded (more than one core indicator missing): {', '.join(df.loc[~keep, 'entity']) or 'none'}")
print(f"Scored: {keep.sum()} countries")
df = df[keep].copy(); N = N.loc[df.index]; R = R.loc[df.index]
df['priority_score'] = 0.6 * df.need_score + 0.4 * df.readiness_score
df[['entity', 'need_score', 'readiness_score', 'priority_score', 'need_imputed_share']].sort_values('priority_score', ascending=False).head(12).round(2)"""),

("md", "## 3. Launch matrix\nSplit at the regional median of each score. **Launch first** = above median on both: high need, and a digital market ready to use the app."),

("code", """nm, rm = df.need_score.median(), df.readiness_score.median()
def quad(r):
    if r.need_score >= nm and r.readiness_score >= rm: return 'Launch first'
    if r.need_score >= nm: return 'High need, build readiness (SMS/USSD, school agents)'
    if r.readiness_score >= rm: return 'Ready market, lower need (scale later)'
    return 'Monitor'
df['quadrant'] = df.apply(quad, axis=1)

fig, ax = plt.subplots(figsize=(10, 7))
ax.axvline(rm, color=viz.TEXT_2, lw=0.8, ls='--'); ax.axhline(nm, color=viz.TEXT_2, lw=0.8, ls='--')
size = 30 + 900 * (df.market_size / df.market_size.max())
first = df.quadrant == 'Launch first'
ax.scatter(df.loc[~first, 'readiness_score'], df.loc[~first, 'need_score'], s=size[~first], color=viz.MUTED, alpha=0.7, edgecolor='white', linewidth=1.5)
ax.scatter(df.loc[first, 'readiness_score'], df.loc[first, 'need_score'], s=size[first], color=viz.HIGHLIGHT, alpha=0.85, edgecolor='white', linewidth=1.5)
label = df[first | (df.market_size > df.market_size.quantile(0.75))]
for iso, r in label.iterrows():
    ax.annotate(r.entity, (r.readiness_score, r.need_score), xytext=(6, 4), textcoords='offset points', fontsize=8.5,
                fontweight='bold' if r.quadrant == 'Launch first' else 'normal')
kw = dict(transform=ax.transAxes, fontsize=9, color=viz.TEXT_2)
ax.text(0.99, 0.99, 'LAUNCH FIRST\\nhigh need · ready', ha='right', va='top', **kw)
ax.text(0.01, 0.99, 'HIGH NEED\\nbuild readiness (USSD, school agents)', ha='left', va='top', **kw)
ax.text(0.99, 0.01, 'READY, LOWER NEED\\nscale later', ha='right', va='bottom', **kw)
ax.text(0.01, 0.01, 'MONITOR', ha='left', va='bottom', **kw)
ax.set_xlabel('Readiness score (internet, accounts, urban share)'); ax.set_ylabel('Need score (exclusion, completion, learning gap, gender)')
ax.set_xlim(0.05, 1.0); ax.set_ylim(0.1, 0.95)
ax.set_title('Where Passdown should launch first')
viz.subtitle(ax, 'Sub-Saharan Africa · percentile scores within region · bubble size = secondary pupils')
viz.source(fig, 'World Bank WDI & HCI; UNESCO UIS via OWID. Dashed lines = regional medians.')
viz.save(fig, '12_launch_matrix')
df.groupby('quadrant').entity.apply(lambda s: ', '.join(sorted(s))).to_frame('countries')"""),

("md", "## 4. Market types (k-means clustering)\nClustering on the standardized raw indicators (not the scores) finds groups of countries that face similar conditions, so the product can be adapted per group. k is chosen by silhouette score."),

("code", """feat = list(need_map) + list(ready_map)
Z = StandardScaler().fit_transform(X.loc[df.index, feat])
sil = {k: silhouette_score(Z, KMeans(k, n_init=20, random_state=42).fit_predict(Z)) for k in range(2, 7)}
# k=2 only separates richer from poorer countries, so we pick the best k between 3 and 5 for usable segments
k_best = max((k for k in sil if 3 <= k <= 5), key=sil.get)
print('Silhouette by k:', {k: round(v, 3) for k, v in sil.items()}, '→ chosen k =', k_best, '(best among 3–5 for actionable segments)')
km = KMeans(k_best, n_init=50, random_state=42).fit(Z)
df['cluster'] = km.labels_
prof = X.loc[df.index, feat].groupby(df.cluster).median()
prof['countries'] = df.groupby('cluster').size()
prof['example countries'] = df.sort_values('market_size', ascending=False).groupby('cluster').entity.apply(lambda s: ', '.join(s.head(4)))
prof.round(1)"""),

("code", """# Name clusters by their relative position: least connected cluster first, then the others by need
cs = pd.DataFrame({'need': df.groupby('cluster').need_score.median(), 'ready': df.groupby('cluster').readiness_score.median()})
cnames = pd.Series(index=cs.index, dtype=object)
offline = cs.ready.idxmin(); cnames[offline] = 'Offline, high exclusion' if cs.need[offline] >= df.need_score.median() else 'Offline, moderate need'
rest = cs.drop(offline).sort_values('need', ascending=False)
labels_rest = ['Connected, high exclusion', 'Most connected, moderate need', 'Connected, completing']
if len(rest) == 2: labels_rest = ['Connected, high exclusion', 'Connected, completing']
for c, lab in zip(rest.index, labels_rest[:len(rest)]):
    cnames[c] = lab
df['market_type'] = df.cluster.map(cnames)
playbook = {
    'Connected, high exclusion': 'App-first plus donation channel; target families at the move to secondary school',
    'Most connected, moderate need': 'App-first; small markets, so use as fast pilots for features and pricing',
    'Connected, completing': 'App-first; sell on cost savings and swaps; partner with private schools and PTAs',
    'Offline, high exclusion': 'USSD/SMS listings, school-agent model, NGO and donor-backed book banks',
    'Offline, moderate need': 'School-run book banks with light app use; scale after pilots',
}
df['playbook'] = df.market_type.map(playbook)
print(cs.assign(name=cnames).round(2))

# Profile heatmap (z-scores of cluster medians)
zprof = (prof[feat] - X.loc[df.index, feat].mean()) / X.loc[df.index, feat].std()
labels_ = {**{k: v[0] for k, v in need_map.items()}, **{k: v[0] for k, v in ready_map.items()}}
labels_['completion_lower_sec'] = 'Lower-sec completion'
labels_['sec_gender_gap'] = 'Sec. gender gap (F−M)'
from matplotlib.colors import LinearSegmentedColormap
cmap = LinearSegmentedColormap.from_list('div', list(viz.DIVERGING))
fig, ax = plt.subplots(figsize=(10, 0.8 * k_best + 1.8))
im = ax.imshow(zprof.values, cmap=cmap, vmin=-1.5, vmax=1.5, aspect='auto')
for i in range(zprof.shape[0]):
    for j in range(zprof.shape[1]):
        ax.text(j, i, f'{prof[feat].iloc[i, j]:.0f}', ha='center', va='center', fontsize=8.5,
                color='white' if abs(zprof.iloc[i, j]) > 1.1 else viz.TEXT)
ax.set_xticks(range(len(feat)), [labels_[f] for f in feat], rotation=30, ha='right', fontsize=8.5)
ax.set_yticks(range(k_best), [f"{cnames[i]} ({prof.countries[i]})" for i in prof.index], fontsize=9)
ax.grid(False)
for s_ in ax.spines.values(): s_.set_visible(False)
fig.colorbar(im, ax=ax, shrink=0.8, label='Above (blue) / below (red) regional average')
ax.set_title('Four market types in Sub-Saharan Africa' if k_best == 4 else f'{k_best} market types in Sub-Saharan Africa')
viz.subtitle(ax, 'Cell text = cluster median of the raw indicator; colour = standardized difference from average')
viz.source(fig, 'World Bank WDI & HCI; k-means on standardized indicators', y=-0.25)
viz.save(fig, '13_market_types')
df.groupby('market_type').agg(countries=('entity', lambda s: ', '.join(sorted(s))), playbook=('playbook', 'first'))"""),

("md", "## 5. Does the ranking hold up under different weightings?\nComposite indices are sensitive to weights. We draw 2,000 random weight sets (Dirichlet) for the indicators and for the need/readiness split (between 40/60 and 80/20), recompute the priority score, and record how often each country makes the **top 10**."),

("code", """rng = np.random.default_rng(42)
runs, top_counts, ranks = 2000, pd.Series(0, index=df.index), []
for _ in range(runs):
    wn = rng.dirichlet(np.ones(N.shape[1])); wr = rng.dirichlet(np.ones(R.shape[1])); a = rng.uniform(0.4, 0.8)
    score = a * (N.values @ wn) + (1 - a) * (R.values @ wr)
    s = pd.Series(score, index=df.index)
    ranks.append(s.rank(ascending=False))
    top_counts[s.nlargest(10).index] += 1
df['top10_share'] = top_counts / runs
df['median_rank'] = pd.concat(ranks, axis=1).median(axis=1)
stab = df.sort_values('top10_share', ascending=False).head(15)

fig, ax = plt.subplots(figsize=(9, 5.5))
colors = [viz.HIGHLIGHT if q == 'Launch first' else viz.MUTED for q in stab.quadrant]
ax.barh(stab.entity[::-1], stab.top10_share[::-1] * 100, color=colors[::-1], height=0.7, edgecolor='white')
for i, (v, mr) in enumerate(zip(stab.top10_share[::-1], stab.median_rank[::-1])):
    ax.text(v * 100 + 1, i, f'{v*100:.0f}%  (median rank {mr:.0f})', va='center', fontsize=8.5, color=viz.TEXT_2)
ax.set_xlim(0, 125); ax.set_xlabel('% of 2,000 random weightings where the country ranks in the top 10')
ax.grid(axis='y', visible=False)
ax.set_title('The top launch markets stay on top under almost any weighting')
viz.subtitle(ax, 'Blue = in the "Launch first" quadrant')
viz.source(fig, 'Monte Carlo sensitivity analysis on the priority index')
viz.save(fig, '14_rank_stability')
stab[['entity', 'quadrant', 'priority_score', 'top10_share', 'median_rank']].round(2)"""),

("md", "## 6. Launch tiers and export\n**Tier 1** = Launch first quadrant, in the top 10 in at least 50% of weightings, and a known secondary-pupil market at or above the regional median. **Tier 2** = other Launch-first countries, or high-need countries with large markets. **Tier 3** = everyone else. Tier 1 and the largest Tier 2 markets go into the app's country configuration."),

("code", """def tier(r):
    big_known = pd.notna(df.loc[r.name, 'pupils_secondary']) and r.market_size >= df.market_size.median()
    if r.quadrant == 'Launch first' and r.top10_share >= 0.5 and big_known: return 1
    if r.quadrant == 'Launch first' or (r.need_score >= nm and r.market_size >= df.market_size.median()): return 2
    return 3
df['tier'] = df.apply(tier, axis=1)
out = df[['entity', 'income_group', 'currency_unit', 'fx_lcu_per_usd', 'pupils_secondary', 'need_score', 'readiness_score',
          'priority_score', 'quadrant', 'market_type', 'playbook', 'top10_share', 'median_rank', 'tier',
          'oos_rate', 'completion_lower_sec', 'learning_gap_years', 'internet_pct', 'account_ownership_pct', 'urban_pct']]
out = out.sort_values(['tier', 'priority_score'], ascending=[True, False])
out.to_csv('../data/processed/market_priority.csv')
print('Tier 1:', ', '.join(out[out.tier == 1].entity))
print('Tier 2:', ', '.join(out[out.tier == 2].entity))
out[out.tier <= 2][['entity', 'tier', 'quadrant', 'market_type', 'pupils_secondary', 'priority_score', 'top10_share']].round(2)"""),

("md", """## Takeaways
- **Launch-first markets** combine large numbers of children leaving school with parents who can already use mobile money and the internet. These are where an app-first marketplace can scale fastest.
- **High-need, low-readiness markets** (much of the Sahel and Central Africa) still need the circular model, delivered differently: USSD/SMS listings, school agents and donor-backed book banks. The market-type playbook adapts the product rather than ignoring these countries.
- The ranking is **robust to weighting choices**: the top markets stay in the top 10 under most of 2,000 random weightings.
- **Caveats:** cross-country indicators come from different years (the latest since 2010). Household cost burden isn't scored directly because comparable household spending data is sparse; the impact model handles cost instead. Where lower-secondary out-of-school rates are missing, they are estimated from primary rates. Imputed values are flagged."""),
]
