CELLS = [
("md", """# 01 · Data cleaning and integration

**Project:** Passdown, a circular marketplace for school materials across Sub-Saharan Africa
**SDG focus:** SDG 12 (12.2 efficient use of resources, 12.5 waste reduction), linked to SDG 4

This notebook turns the four provided datasets (plus optional World Bank exports) into analysis-ready tables:

| Output | Grain | Used by |
|---|---|---|
| `panel_country_year.csv` | country × year | EDA, forecasting |
| `snapshot_country_latest.csv` | one row per country (latest value since 2010) | priority index, clustering, app config |
| `oosc_regions.csv` | World Bank region × year | regional trends, 2030 forecast |
| `data_quality_log.csv` | one row per issue | methods section / README |

**World Bank inputs:** drop World Bank Databank CSV exports into `data/raw/` named `wdi*.csv` (World Development Indicators) and `hci*.csv` (Human Capital Index). They are picked up and merged automatically. Without them the notebook runs on the four provided files alone."""),

("code", """import sys, os
sys.path.insert(0, os.path.abspath('../src'))
import numpy as np, pandas as pd
from data_utils import load_owid, load_databank, latest
from regions import REGIONS

RAW, OUT = '../data/raw', '../data/processed'
os.makedirs(OUT, exist_ok=True)
pd.set_option('display.width', 160, 'display.max_columns', 30)
issues = []   # data-quality log
def log(dataset, issue, action, n=None):
    issues.append({'dataset': dataset, 'issue': issue, 'action': action, 'rows_affected': n})"""),

("md", "## 1. Load the provided datasets\nColumn names are shortened, and each row is tagged as a country or an aggregate (regions, income groups, World) with its World Bank region."),

("code", """basic  = load_owid(f'{RAW}/basic_edu_share.csv')
gender = load_owid(f'{RAW}/gender_edu_gap.csv')
oosc   = load_owid(f'{RAW}/out_of_school_children.csv')
lays   = load_owid(f'{RAW}/learning_adjusted_years.csv')

overview = pd.DataFrame([{
    'dataset': name, 'rows': len(d), 'countries': d.loc[d.is_country, 'iso3'].nunique(),
    'aggregate_rows': int((~d.is_country).sum()), 'years': f"{d.year.min()}–{d.year.max()}",
} for name, d in [('basic_edu_share', basic), ('gender_edu_gap', gender),
                  ('out_of_school_children', oosc), ('learning_adjusted_years', lays)]])
overview"""),

("md", "## 2. Clean each dataset"),

("md", "### 2a. Enrolment (gender_edu_gap)\nThe file reaches back to 1820 through historical reconstructions. Modern analysis uses **1970 onwards**. We derive average enrolment, gender gaps (female minus male) and the **primary-to-secondary drop**: the fall in net enrolment between the two levels in the same year, which approximates the children lost at the transition."),

("code", """n_hist = int((gender.year < 1970).sum())
gender = gender[gender.year >= 1970].copy()
log('gender_edu_gap', 'Historical rows before 1970 (reconstructed estimates)', 'Excluded from modern analysis', n_hist)

# Net enrolment rates cannot exceed 100; clip and log any overshoot
for c in ['pri_ner_f', 'pri_ner_m', 'sec_ner_f', 'sec_ner_m']:
    over = int((gender[c] > 100).sum())
    if over:
        log('gender_edu_gap', f'{c} above 100%', 'Clipped to 100', over)
    gender[c] = gender[c].clip(upper=100)

gender['pri_ner'] = gender[['pri_ner_f', 'pri_ner_m']].mean(axis=1, skipna=False)
gender['sec_ner'] = gender[['sec_ner_f', 'sec_ner_m']].mean(axis=1, skipna=False)
gender['transition_drop'] = gender['pri_ner'] - gender['sec_ner']          # percentage points lost
gender['sec_gender_gap'] = gender['sec_ner_f'] - gender['sec_ner_m']       # + favours girls
gender['pri_gender_gap'] = gender['pri_ner_f'] - gender['pri_ner_m']
gender['sec_gpi'] = gender['sec_ner_f'] / gender['sec_ner_m']             # gender parity index
gender['ter_gpi'] = gender['ter_ger_f'] / gender['ter_ger_m']

both = gender[gender.is_country & gender.pri_ner.notna() & gender.sec_ner.notna()]
print(f"Country-years with both primary and secondary enrolment: {len(both):,} "
      f"({both.iso3.nunique()} countries)")
gender.loc[gender.is_country, ['pri_ner', 'sec_ner', 'transition_drop', 'sec_gender_gap', 'sec_gpi']].describe().round(2)"""),

("md", "### 2b. Out-of-school children\nTotals and female share are derived. The World Bank regional rows are kept separately because they are complete for 1970–2019, while country series have gaps."),

("code", """oosc['oosc_total'] = oosc['oosc_m'] + oosc['oosc_f']
oosc['oosc_female_share'] = oosc['oosc_f'] / oosc['oosc_total']

wb_regions = {
    'Sub-Saharan Africa (WB)': 'Sub-Saharan Africa', 'South Asia (WB)': 'South Asia',
    'East Asia and the Pacific (WB)': 'East Asia & Pacific', 'Europe and Central Asia (WB)': 'Europe & Central Asia',
    'Latin America and Caribbean (WB)': 'Latin America & Caribbean',
    'Middle East and North Africa (WB)': 'Middle East & North Africa', 'North America (WB)': 'North America',
    'World': 'World',
}
oosc_regions = (oosc[oosc.entity.isin(wb_regions)]
                .assign(region=lambda d: d.entity.map(wb_regions))
                [['region', 'year', 'oosc_m', 'oosc_f', 'oosc_total', 'oosc_female_share']]
                .sort_values(['region', 'year']).reset_index(drop=True))

oosc_c = oosc[oosc.is_country]
coverage = oosc_c.groupby('iso3').year.agg(['count', 'max'])
print(f"Countries with any out-of-school data: {len(coverage)}; with data in 2015 or later: {(coverage['max'] >= 2015).sum()}")
missing_focus = [c for c in ['NGA', 'COD', 'ETH', 'KEN', 'GHA', 'TZA', 'UGA', 'ZAF'] if c not in coverage.index]
print('Focus countries missing from out-of-school file:', missing_focus or 'none')
for c in missing_focus:
    log('out_of_school_children', f'{c} absent from file', 'Fill from WDI out-of-school rates (SE.PRM.UNER.ZS, SE.SEC.UNER.LO.ZS) if provided')
oosc_regions.pivot(index='year', columns='region', values='oosc_total').div(1e6).round(1).iloc[[0, 10, 20, 30, 40, -1]]"""),

("md", "### 2c. Learning-Adjusted Years of School\nLAYS exists for only a few years (mostly 2017, 2018 and 2020). Identical values in consecutive editions suggest the figure was carried forward rather than re-measured. We flag those rather than treat them as new observations."),

("code", """lays = lays.sort_values(['iso3', 'year'])
lays['carried_forward'] = lays.groupby('iso3')['lays'].diff().eq(0)
n_cf = int(lays.loc[lays.is_country, 'carried_forward'].sum())
log('learning_adjusted_years', 'Value identical to previous edition (likely carried forward)', 'Flagged; latest distinct value used', n_cf)
print(f"Carried-forward LAYS values: {n_cf} of {int(lays.is_country.sum())} country rows")
print('Rows per year:', lays[lays.is_country].year.value_counts().sort_index().to_dict())
lays[lays.iso3.isin(['NGA', 'GHA', 'KEN', 'ETH', 'ZAF'])][['entity', 'year', 'lays', 'carried_forward']]"""),

("md", "### 2d. Basic education share\nCountry values exist only for 2015 and 2020. The long history (1870–2010) is available for OECD-defined world regions and is used for the context chart."),

("code", """basic_hist = basic[~basic.is_country].copy()
basic_c = basic[basic.is_country].pivot_table(index='iso3', columns='year', values='no_formal_edu_pct')
basic_c.columns = [f'no_formal_edu_{y}' for y in basic_c.columns]
basic_c['no_formal_edu_change'] = basic_c['no_formal_edu_2020'] - basic_c['no_formal_edu_2015']
print(f"Countries with 2015 and 2020 values: {basic_c.dropna().shape[0]}")
basic_c.sort_values('no_formal_edu_2020', ascending=False).head(8).round(1)"""),

("md", "## 3. Optional World Bank inputs\nIf `wdi*.csv` / `hci*.csv` exports exist in `data/raw/`, they are reshaped to wide form with readable column names. If not, this step is skipped."),

("code", """WDI_NAMES = {
    'SE.PRM.UNER.ZS': 'oos_rate_primary', 'SE.SEC.UNER.LO.ZS': 'oos_rate_lower_sec',
    'SE.PRM.CMPT.ZS': 'completion_primary', 'SE.SEC.CMPT.LO.ZS': 'completion_lower_sec',
    'SE.SEC.ENRL': 'pupils_secondary', 'SE.PRM.ENRL': 'pupils_primary',
    'SP.SEC.TOTL.IN': 'pop_secondary_age', 'SE.XPD.SECO.PC.ZS': 'gov_spend_per_sec_student_pct_gdppc',
    'NY.GDP.PCAP.CD': 'gdp_per_capita_usd', 'PA.NUS.FCRF': 'fx_lcu_per_usd',
    'SP.URB.TOTL.IN.ZS': 'urban_pct', 'IT.NET.USER.ZS': 'internet_pct', 'FX.OWN.TOTL.ZS': 'account_ownership_pct',
    'HD.HCI.EYRS': 'expected_years_school', 'HD.HCI.HLOS': 'harmonized_test_score',
}
wb_long = pd.concat([d for d in [load_databank(f'{RAW}/wdi*.csv'), load_databank(f'{RAW}/hci*.csv')] if d is not None]
                    or [pd.DataFrame(columns=['iso3', 'year', 'code', 'value'])])
if len(wb_long):
    wb_long = wb_long[wb_long.code.isin(WDI_NAMES)]   # keep only the indicators we use
    wb_long['code'] = wb_long['code'].map(WDI_NAMES).fillna(wb_long['code'])
    wb = wb_long.pivot_table(index=['iso3', 'year'], columns='code', values='value').reset_index()
    print(f"World Bank data loaded: {wb.shape[0]:,} country-years, indicators: {sorted(c for c in wb.columns if c not in ('iso3','year'))}")
else:
    wb = pd.DataFrame(columns=['iso3', 'year'])
    print('No World Bank exports found in data/raw/ — continuing with the four provided datasets only.')
    log('World Bank WDI/HCI', 'Not yet provided', 'Pipeline runs without it; rerun after adding wdi*.csv / hci*.csv')"""),

("md", "## 4. Build the country-year panel\nOuter join on country code and year (1970 onwards), keeping countries only."),

("code", """keys = ['iso3', 'year']
g_cols = ['pri_ner_f', 'pri_ner_m', 'sec_ner_f', 'sec_ner_m', 'pri_ner', 'sec_ner', 'transition_drop',
          'sec_gender_gap', 'pri_gender_gap', 'sec_gpi', 'ter_ger_f', 'ter_ger_m', 'ter_gpi']
parts = [
    gender.loc[gender.is_country, keys + g_cols],
    oosc.loc[oosc.is_country, keys + ['oosc_m', 'oosc_f', 'oosc_total', 'oosc_female_share']],
    lays.loc[lays.is_country, keys + ['lays', 'carried_forward']].rename(columns={'carried_forward': 'lays_carried_forward'}),
    basic.loc[basic.is_country, keys + ['no_formal_edu_pct']],
]
if len(wb):
    parts.append(wb[wb.iso3.isin(set(gender.iso3) | set(oosc.iso3) | set(lays.iso3))])
panel = parts[0]
for p in parts[1:]:
    panel = panel.merge(p, on=keys, how='outer')
panel = panel[panel.year >= 1970]

names = pd.concat([d.loc[d.is_country, ['iso3', 'entity', 'region']] for d in (gender, oosc, lays, basic)]).drop_duplicates('iso3')
panel = names.merge(panel, on='iso3', how='right').sort_values(keys).reset_index(drop=True)

# Derived indicators that need World Bank columns
if {'expected_years_school', 'lays'} <= set(panel.columns):
    panel['learning_gap_years'] = panel['expected_years_school'] - panel['lays']   # schooling years without learning

unclassified = panel.loc[panel.region == 'Unclassified', 'entity'].unique()
if len(unclassified):
    log('all', f'No World Bank region for: {", ".join(map(str, unclassified))}', 'Kept in panel; excluded from regional summaries')
print(f"Panel: {panel.shape[0]:,} rows × {panel.shape[1]} columns, {panel.iso3.nunique()} countries, {panel.year.min()}–{panel.year.max()}")
panel[panel.iso3 == 'GHA'].dropna(how='all', axis=1).tail(5)"""),

("md", "## 5. Latest-value snapshot (one row per country)\nFor cross-country comparison, the priority index and app configuration: the most recent non-missing value of each indicator **since 2010**, with the year it came from so stale values are visible."),

("code", """snap_cols = [c for c in ['pri_ner', 'sec_ner', 'transition_drop', 'sec_gender_gap', 'sec_gpi', 'ter_gpi',
                          'oosc_total', 'oosc_female_share', 'lays', 'no_formal_edu_pct',
                          'oos_rate_primary', 'oos_rate_lower_sec', 'completion_primary', 'completion_lower_sec',
                          'pupils_secondary', 'pupils_primary', 'pop_secondary_age', 'gov_spend_per_sec_student_pct_gdppc',
                          'gdp_per_capita_usd', 'fx_lcu_per_usd', 'urban_pct', 'internet_pct',
                          'account_ownership_pct', 'expected_years_school', 'learning_gap_years']
             if c in panel.columns]
snapshot = latest(panel, snap_cols, since=2010)
snapshot = names.set_index('iso3').join(snapshot, how='right')
snapshot = snapshot.join(basic_c[['no_formal_edu_change']])

# The drop must compare primary and secondary from the SAME year, so pull both from the row the drop came from
same_year = (panel.loc[panel.transition_drop.notna() & (panel.year >= 2010), ['iso3', 'year', 'pri_ner', 'sec_ner']]
             .sort_values('year').groupby('iso3').tail(1).set_index('iso3')
             .rename(columns={'pri_ner': 'pri_ner_at_drop', 'sec_ner': 'sec_ner_at_drop'}).drop(columns='year'))
snapshot = snapshot.join(same_year)
value_cols = [c for c in snap_cols]
meta_path = f'{RAW}/meta_hci_country.csv'
if os.path.exists(meta_path):
    meta = pd.read_csv(meta_path, encoding='utf-8-sig').rename(columns={'Country Code': 'iso3', 'Income Group': 'income_group', 'Currency Unit': 'currency_unit'})
    snapshot = snapshot.join(meta.set_index('iso3')[['income_group', 'currency_unit']])
snapshot['indicator_coverage'] = snapshot[value_cols].notna().mean(axis=1).round(2)
print(f"Snapshot: {len(snapshot)} countries; Sub-Saharan Africa: {(snapshot.region == 'Sub-Saharan Africa').sum()}")
snapshot[snapshot.region == 'Sub-Saharan Africa'][['entity', 'pri_ner_at_drop', 'sec_ner_at_drop', 'transition_drop', 'transition_drop_year',
                                                    'sec_gender_gap', 'lays', 'indicator_coverage']].sort_values('transition_drop', ascending=False).head(10).round(1)"""),

("md", "## 6. Missing-data report\nShare of countries with a value since 2010 for each indicator: overall and for Sub-Saharan Africa, the launch region."),

("code", """miss = pd.DataFrame({
    'all_countries_%': snapshot[value_cols].notna().mean().mul(100).round(0),
    'sub_saharan_africa_%': snapshot.loc[snapshot.region == 'Sub-Saharan Africa', value_cols].notna().mean().mul(100).round(0),
}).sort_values('sub_saharan_africa_%')
for col, row in miss.iterrows():
    if row['sub_saharan_africa_%'] < 50:
        log('snapshot', f'{col}: only {row["sub_saharan_africa_%"]:.0f}% of SSA countries have a value since 2010',
            'Use with caution; impute within region only, and flag imputed values')
miss"""),

("md", "## 7. Save outputs"),

("code", """panel.to_csv(f'{OUT}/panel_country_year.csv', index=False)
snapshot.reset_index().rename(columns={'index': 'iso3'}).to_csv(f'{OUT}/snapshot_country_latest.csv', index=False)
oosc_regions.to_csv(f'{OUT}/oosc_regions.csv', index=False)
basic_hist[['entity', 'year', 'no_formal_edu_pct', 'some_formal_edu_pct']].to_csv(f'{OUT}/basic_edu_regions_history.csv', index=False)
qlog = pd.DataFrame(issues)
qlog.to_csv(f'{OUT}/data_quality_log.csv', index=False)
for f in sorted(os.listdir(OUT)):
    print(f"{f:40s} {os.path.getsize(f'{OUT}/{f}')/1024:8.1f} KB")
qlog"""),

("md", """## Notes for the methods section
- **Aggregates vs countries:** rows without an ISO3 code, or with an `OWID_` code (except Kosovo), are aggregates and are excluded from country analysis.
- **Primary-to-secondary drop** is a cross-sectional proxy (same-year difference in net enrolment), not a tracked cohort. Treat it as an indicator of retention, not a measured dropout rate.
- **LAYS** values carried forward between editions are flagged, and the snapshot uses the latest value.
- **Gaps** (for example Nigeria missing from the out-of-school file) are filled from World Bank WDI rates where provided, never from estimates outside the stated sources."""),
]
