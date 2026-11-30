"""Loaders for the provided OWID files and optional World Bank Databank exports."""
import glob
import os
import re

import numpy as np
import pandas as pd

from regions import is_country, region

RENAME = {
    "Share of population with no formal education, 1820-2020": "no_formal_edu_pct",
    "Share of population with some formal education, 1820-2020": "some_formal_edu_pct",
    "Combined gross enrolment ratio for tertiary education, female": "ter_ger_f",
    "Combined gross enrolment ratio for tertiary education, male": "ter_ger_m",
    "Combined total net enrolment rate, secondary, male": "sec_ner_m",
    "Combined total net enrolment rate, secondary, female": "sec_ner_f",
    "Combined total net enrolment rate, primary, female": "pri_ner_f",
    "Combined total net enrolment rate, primary, male": "pri_ner_m",
    "Out-of-school children, adolescents and youth of primary and secondary school age, male (number)": "oosc_m",
    "Out-of-school children, adolescents and youth of primary and secondary school age, female (number)": "oosc_f",
    "Learning-Adjusted Years of School": "lays",
}


def load_owid(path):
    df = pd.read_csv(path).rename(columns=RENAME).rename(columns={"Entity": "entity", "Code": "iso3", "Year": "year"})
    df["is_country"] = df["iso3"].apply(is_country)
    df["region"] = np.where(df["is_country"], df["iso3"].map(region), "Aggregate")
    return df


def load_databank(pattern):
    """Parse World Bank Databank CSV exports (wide year columns like '2015 [YR2015]').

    Returns a long frame: iso3, year, code, value. Returns None if no file matches.
    """
    files = [f for f in glob.glob(pattern) if os.path.isfile(f)]
    if not files:
        return None
    frames = []
    for f in files:
        raw = pd.read_csv(f, encoding="utf-8-sig")
        raw = raw.rename(columns={"Indicator Code": "Series Code"})  # HCI bulk files use 'Indicator Code'
        raw = raw.loc[:, ~raw.columns.str.startswith("Unnamed")]
        raw = raw.dropna(subset=["Country Code", "Series Code"])  # drops Databank footer rows
        year_cols = [c for c in raw.columns if re.match(r"^\d{4}", str(c))]
        long = raw.melt(id_vars=["Country Code", "Series Code"], value_vars=year_cols,
                        var_name="year", value_name="value")
        long["year"] = long["year"].str[:4].astype(int)
        long["value"] = pd.to_numeric(long["value"].astype(str).replace({"..": np.nan, "": np.nan}), errors="coerce")
        frames.append(long.rename(columns={"Country Code": "iso3", "Series Code": "code"}))
    out = pd.concat(frames).dropna(subset=["value"]).drop_duplicates(["iso3", "year", "code"])
    return out


def latest(df, cols, since=2010, key="iso3"):
    """Most recent non-null value per country for each column, with the year it came from."""
    rows = {}
    for c in cols:
        s = df.loc[df[c].notna() & (df["year"] >= since), [key, "year", c]]
        s = s.sort_values("year").groupby(key).tail(1).set_index(key)
        rows[c] = s[c]
        rows[f"{c}_year"] = s["year"]
    return pd.DataFrame(rows)
