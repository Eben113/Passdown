CELLS = [
("md", """# 04 · Out-of-school forecast to 2030

If recent trends continue, how many children will be out of school in Sub-Saharan Africa by 2030, the SDG deadline?

**Method:** log-linear trend fitted to 2010–2019 (the period after the 2000s fall stalled), with 90% prediction intervals from the regression residuals. The model is checked by fitting on 2010–2016 and predicting 2017–2019. This is a trend projection, not a causal model: it shows the scale of the problem Passdown's launch markets face if nothing changes."""),

("code", """import sys, os
sys.path.insert(0, os.path.abspath('../src'))
import numpy as np, pandas as pd
import matplotlib.pyplot as plt
import viz
viz.apply()
r = pd.read_csv('../data/processed/oosc_regions.csv').pivot(index='year', columns='region', values='oosc_total') / 1e6
r['Rest of world'] = r['World'] - r['Sub-Saharan Africa']
T_T = 1.86  # two-sided 90% t critical value, ~8 degrees of freedom

def fit(series, start, end):
    s = series.loc[start:end]
    x, y = s.index.values.astype(float), np.log(s.values)
    X = np.c_[np.ones_like(x), x]
    beta, res, *_ = np.linalg.lstsq(X, y, rcond=None)
    sigma = np.sqrt(((y - X @ beta) ** 2).sum() / (len(y) - 2))
    XtX_inv = np.linalg.inv(X.T @ X)
    return beta, sigma, XtX_inv

def predict(beta, sigma, XtX_inv, years):
    Xn = np.c_[np.ones(len(years)), years]
    mu = Xn @ beta
    se = sigma * np.sqrt(1 + np.einsum('ij,jk,ik->i', Xn, XtX_inv, Xn))
    return np.exp(mu), np.exp(mu - T_T * se), np.exp(mu + T_T * se)

# Back-test: fit 2010–2016, predict 2017–2019
bt = {}
for reg in ['Sub-Saharan Africa', 'Rest of world']:
    b, s, inv = fit(r[reg], 2010, 2016)
    pred, lo, hi = predict(b, s, inv, np.array([2017, 2018, 2019.]))
    actual = r[reg].loc[2017:2019].values
    bt[reg] = {'MAPE %': np.mean(np.abs(pred - actual) / actual) * 100, 'actual inside 90% interval': int(((actual >= lo) & (actual <= hi)).sum())}
pd.DataFrame(bt).T.round(2)"""),

("code", """years = np.arange(2020, 2031).astype(float)
out = {}
fig, ax = plt.subplots(figsize=(9, 4.6))
for reg, col in [('Sub-Saharan Africa', viz.HIGHLIGHT), ('Rest of world', viz.MUTED)]:
    b, s, inv = fit(r[reg], 2010, 2019)
    mu, lo, hi = predict(b, s, inv, years)
    out[reg] = pd.DataFrame({'forecast_m': mu, 'lo90_m': lo, 'hi90_m': hi}, index=years.astype(int))
    ax.plot(r.index[r.index >= 2000], r.loc[2000:, reg], color=col, lw=2.5 if reg != 'Rest of world' else 2)
    ax.plot(years, mu, color=col, lw=2, ls='--')
    ax.fill_between(years, lo, hi, color=col, alpha=0.15)
    ax.annotate(f"{reg} {mu[-1]:.0f}M\\n(90%: {lo[-1]:.0f}–{hi[-1]:.0f}M)", (2030, mu[-1]), xytext=(6, 16 if reg == 'Sub-Saharan Africa' else -16), textcoords='offset points',
                va='center', fontsize=9, fontweight='bold' if reg == 'Sub-Saharan Africa' else 'normal')
ax.axvline(2019.5, color=viz.GRID, lw=1); ax.text(2020, ax.get_ylim()[1] * 0.97, 'projection →', color=viz.TEXT_2, fontsize=8, va='top')
ax.set_xlim(2000, 2036); ax.set_ylim(0); ax.set_ylabel('Out-of-school children (millions)')
ax.set_title('On current trends, Sub-Saharan Africa passes 110 million out-of-school children by 2030' if out['Sub-Saharan Africa'].forecast_m.iloc[-1] > 110
             else 'Out-of-school children: trend projection to 2030')
viz.subtitle(ax, 'Log-linear trend fitted to 2010–2019; shaded = 90% prediction interval')
viz.source(fig, 'UNESCO UIS via Our World in Data; Passdown projection (notebook 04)')
viz.save(fig, '19_oosc_forecast_2030')
fc = pd.concat(out, axis=1)
fc.to_csv('../data/processed/oosc_forecast_2030.csv')
fc.loc[[2025, 2030]].round(1)"""),

("code", """ssa = out['Sub-Saharan Africa']; row = out['Rest of world']
share2030 = ssa.forecast_m.iloc[-1] / (ssa.forecast_m.iloc[-1] + row.forecast_m.iloc[-1]) * 100
print(f"Sub-Saharan Africa 2030: {ssa.forecast_m.iloc[-1]:.0f}M (90% interval {ssa.lo90_m.iloc[-1]:.0f}–{ssa.hi90_m.iloc[-1]:.0f}M)")
print(f"Projected share of the world total in 2030: {share2030:.0f}% (2019: 40%)")
pd.Series({'ssa_2030_m': ssa.forecast_m.iloc[-1], 'ssa_2030_lo': ssa.lo90_m.iloc[-1], 'ssa_2030_hi': ssa.hi90_m.iloc[-1],
           'ssa_share_2030': share2030}).round(1).to_csv('../reports/forecast_headlines.csv')"""),

("md", """**Limits:** UNESCO revised its out-of-school estimates after 2019, and COVID-19 disrupted schooling in 2020–22. Neither is in this series, so treat the projection as a "trend continues" baseline. The point for Passdown is the direction: the region's share of the global problem keeps growing, so tools that cut the cost of staying in school matter most there."""),
]
