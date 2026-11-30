"""
DV5 - Women's education by continent, 1990-2021
Data visualization project "The Invisible Progress" - SUPSI 2026-27

Input : data/raw/dv5_education/average-years-of-schooling-among-women.csv
        (OWID, from UNDP Human Development Report 2025)
        data/raw/dv2_child_mortality/child-mortality.csv (for the link in Step 7)
        continents + population via regions.py
Output: data/processed/dv5/dataset.tsv, metadata.txt, flourish_lines.csv
        assets/dataviz/dv5_women_education.zip

Run from the project folder:  python3 scripts/dv5_women_education.py
"""

from pathlib import Path
import sys
import zipfile
import pandas as pd

sys.path.append(str(Path(__file__).resolve().parent))
from regions import load_continents, load_population, CONTINENTS

PROJECT = Path(__file__).resolve().parent.parent
RAW_FILE = PROJECT / "data/raw/dv5_education/average-years-of-schooling-among-women.csv"
CM_FILE = PROJECT / "data/raw/dv2_child_mortality/child-mortality.csv"
OUT_DIR = PROJECT / "data/processed/dv5"
ZIP_FILE = PROJECT / "assets/dataviz/dv5_women_education.zip"
YEAR_START, YEAR_END = 1990, 2021
VALUE = "Women"
CM = "Under-five mortality rate (selected)"
ORDER = ["World"] + CONTINENTS

# Step 1 - Load the raw data and keep the period
df = pd.read_csv(RAW_FILE)
print(f"Raw data: {df.shape[0]} rows, years {df['Year'].min()}-{df['Year'].max()}")
df = df[df["Year"].between(YEAR_START, YEAR_END)]

# Step 2 - World value taken directly from the source (UNDP global estimate)
world = df[df["Entity"] == "World"][["Year", VALUE]].rename(columns={"Year": "year", VALUE: "women_schooling_years"})
world.insert(0, "region", "World")

# Step 3 - Countries with their continent and population
c = df[df["Code"].str.len() == 3].rename(columns={"Code": "code", "Year": "year"})
c = c.merge(load_continents(), on="code").merge(load_population(), on=["code", "year"])
allpop = load_population().merge(load_continents(), on="code")
total_pop = allpop.groupby(["continent", "year"])["population"].sum()
cov = c.groupby(["continent", "year"])["population"].sum() / total_pop
print("Population coverage per continent (1990 / 2000 / 2021):")
print(cov.unstack("year")[[1990, 2000, YEAR_END]].round(2).to_string())

# Step 4 - Continents: population-weighted average, built backwards from 2021
#   Some countries only enter the data later (e.g. Ethiopia in 2000). A plain average
#   would jump when they enter. So we start from 2021 (almost all countries reported)
#   and go back one year at a time, using only the change in the countries that have
#   data in BOTH years. A country entering the data never creates a jump.
def wmean(d):
    return (d[VALUE] * d["population"]).sum() / d["population"].sum()

rows = []
for cont in CONTINENTS:
    d = c[c["continent"] == cont]
    level = wmean(d[d["year"] == YEAR_END])
    rows.append((cont, YEAR_END, level))
    for y in range(YEAR_END, YEAR_START, -1):
        now, before = d[d["year"] == y], d[d["year"] == y - 1]
        both = set(now["code"]) & set(before["code"])
        level = level * wmean(before[before["code"].isin(both)]) / wmean(now[now["code"].isin(both)])
        rows.append((cont, y - 1, level))
cont = pd.DataFrame(rows, columns=["region", "year", "women_schooling_years"])

# Step 5 - Combine, round, order, check
out = pd.concat([world, cont], ignore_index=True)
out["women_schooling_years"] = out["women_schooling_years"].round(2)
out["region"] = pd.Categorical(out["region"], ORDER, ordered=True)
out = out.sort_values(["region", "year"]).reset_index(drop=True)
n = YEAR_END - YEAR_START + 1
assert len(out) == len(ORDER) * n and out.notna().all().all(), "Missing values"
print(f"Clean data: {len(out)} rows = {len(ORDER)} regions x {n} years")

# Step 6 - Save dataset, metadata, Flourish file, zip
OUT_DIR.mkdir(parents=True, exist_ok=True)
out.to_csv(OUT_DIR / "dataset.tsv", sep="\t", index=False)
out.pivot(index="year", columns="region", values="women_schooling_years")[ORDER].round(1).reset_index().to_csv(OUT_DIR / "flourish_lines.csv", index=False)
(OUT_DIR / "metadata.txt").write_text(f"""Women's education by continent ({YEAR_START}-{YEAR_END})
-
Data source: Our World in Data - Average years of schooling among women (UNDP, Human Development Report 2025; original data from Barro and Lee 2018, UNESCO Institute for Statistics, DHS and MICS surveys, Eurostat)
https://ourworldindata.org/grapher/mean-years-of-schooling-female
Continents and population: Our World in Data
Description: average number of years women aged 25 and older spent in formal education (repeated grades not counted), for the world and the 6 continents, {YEAR_START}-{YEAR_END}.
World values come directly from the source. Continent values are averages of their countries, where bigger countries count more. Some countries only have data from around 2000 (e.g. Ethiopia). To stop the continent lines from jumping when such a country appears, the lines were built backwards from {YEAR_END}, using for each year only the change in countries that have data in both years.


region
Continent as defined by Our World in Data, or "World"

year
Calendar year

women_schooling_years
Average years of schooling of women aged 25+, in years (rounded to 2 decimals)
""", encoding="utf-8")
with zipfile.ZipFile(ZIP_FILE, "w", zipfile.ZIP_DEFLATED) as z:
    z.write(OUT_DIR / "dataset.tsv", "dataset.tsv")
    z.write(OUT_DIR / "metadata.txt", "metadata.txt")

p = out.pivot(index="region", columns="year", values="women_schooling_years")
p["gain"] = p[YEAR_END] - p[YEAR_START]
print(p[[1990, 2000, 2010, 2021, "gain"]].round(1).to_string())

# Step 7 - Link with child mortality (numbers used in the text, not in the chart)
cm = pd.read_csv(CM_FILE)
raw = pd.read_csv(RAW_FILE)
m = raw[raw["Code"].str.len() == 3].merge(cm, on=["Code", "Year"])
for y in (YEAR_START, YEAR_END):
    s = m[m["Year"] == y]
    print(f"{y}: {len(s)} countries, correlation women's schooling vs child mortality = {s[VALUE].corr(s[CM]):.2f}")
s = m[m["Year"] == YEAR_END]
lo, hi = s[s[VALUE] < 5], s[s[VALUE] >= 10]
print(f"{YEAR_END}: average child mortality where women have <5 years of school = {lo[CM].mean():.1f}% ({len(lo)} countries), "
      f"where >=10 years = {hi[CM].mean():.1f}% ({len(hi)} countries)")
w = m[m["Year"].isin([YEAR_START, YEAR_END])].pivot(index="Code", columns="Year", values=[VALUE, CM]).dropna()
gain = w[(VALUE, YEAR_END)] - w[(VALUE, YEAR_START)]
drop = w[(CM, YEAR_START)] - w[(CM, YEAR_END)]
print(f"Correlation gain in schooling vs drop in child mortality ({len(w)} countries): {gain.corr(drop):.2f}")
