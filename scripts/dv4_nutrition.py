"""
DV4 - Undernourishment by continent, 2001-2021
Data visualization project "The Invisible Progress" - SUPSI 2026-27

Input : data/raw/dv4_nutrition/prevalence-of-undernourishment.csv  (OWID, FAO)
        continents + population via regions.py
Output: data/processed/dv4/dataset.tsv, metadata.txt, flourish_lines.csv
        assets/dataviz/dv4_nutrition.zip

Run from the project folder:  python3 scripts/dv4_nutrition.py
"""

from pathlib import Path
import sys
import zipfile
import pandas as pd

sys.path.append(str(Path(__file__).resolve().parent))
from regions import continent_weighted_mean, CONTINENTS

PROJECT = Path(__file__).resolve().parent.parent
RAW_FILE = PROJECT / "data/raw/dv4_nutrition/prevalence-of-undernourishment.csv"
OUT_DIR = PROJECT / "data/processed/dv4"
ZIP_FILE = PROJECT / "assets/dataviz/dv4_nutrition.zip"
# The FAO country series starts in 2001, so this chart covers 2001-2021
YEAR_START, YEAR_END = 2001, 2021
VALUE = "2.1.1 prevalence of undernourishment - Value (percent)"
ORDER = ["World"] + CONTINENTS

# Step 1 - Load the raw data and keep the period
df = pd.read_csv(RAW_FILE)
print(f"Raw data: {df.shape[0]} rows, years {df['Year'].min()}-{df['Year'].max()}")
df = df[df["Year"].between(YEAR_START, YEAR_END)]

# Step 2 - World value taken directly from the source (FAO global estimate)
world = df[df["Entity"] == "World"][["Year", VALUE]].rename(columns={"Year": "year", VALUE: "undernourished_pct"})
world.insert(0, "region", "World")

# Step 3 - Continents: population-weighted average of their countries
#          (FAO reports "below 2.5%" as 2.5, so 2.5% is the lowest possible value)
cont = continent_weighted_mean(df[df["Code"].str.len() == 3], VALUE)
print("Lowest population coverage per continent:")
print(cont.groupby("continent")["coverage"].min().round(2).to_string())
cont = cont.rename(columns={"continent": "region", VALUE: "undernourished_pct"})[["region", "year", "undernourished_pct"]]

# Step 4 - Combine, round, order
out = pd.concat([world, cont], ignore_index=True)
out["undernourished_pct"] = out["undernourished_pct"].round(1)
out["region"] = pd.Categorical(out["region"], ORDER, ordered=True)
out = out.sort_values(["region", "year"]).reset_index(drop=True)

# Step 5 - Checks
n = YEAR_END - YEAR_START + 1
assert len(out) == len(ORDER) * n and out.notna().all().all(), "Missing values"
print(f"Clean data: {len(out)} rows = {len(ORDER)} regions x {n} years")

# Step 6 - Save dataset, metadata, Flourish file, zip
OUT_DIR.mkdir(parents=True, exist_ok=True)
out.to_csv(OUT_DIR / "dataset.tsv", sep="\t", index=False)
out.pivot(index="year", columns="region", values="undernourished_pct")[ORDER].reset_index().to_csv(OUT_DIR / "flourish_lines.csv", index=False)
(OUT_DIR / "metadata.txt").write_text(f"""Undernourishment by continent ({YEAR_START}-{YEAR_END})
-
Data source: Our World in Data - Share of people who are undernourished (Food and Agriculture Organization of the United Nations, 2025)
https://ourworldindata.org/grapher/prevalence-of-undernourishment
Continents and population: Our World in Data
Description: share of the population that does not get enough calories for a normal, active and healthy life, for the world and the 6 continents, {YEAR_START}-{YEAR_END}.
Continent values are population-weighted averages of their countries. FAO reports values below 2.5% as 2.5%.


region
Continent as defined by Our World in Data, or "World"

year
Calendar year

undernourished_pct
Share of the population that is undernourished, in % (rounded to 1 decimal)
""", encoding="utf-8")
with zipfile.ZipFile(ZIP_FILE, "w", zipfile.ZIP_DEFLATED) as z:
    z.write(OUT_DIR / "dataset.tsv", "dataset.tsv")
    z.write(OUT_DIR / "metadata.txt", "metadata.txt")

p = out.pivot(index="region", columns="year", values="undernourished_pct")
print(p[[2001, 2010, 2015, 2019, 2021]].to_string())

# Step 7 - Link with life expectancy (numbers used in the text, not in the chart)
le = pd.read_csv(PROJECT / "data/raw/dv1_life_expectancy/life-expectancy.csv")
raw = pd.read_csv(RAW_FILE)
m = raw[raw["Code"].str.len() == 3].merge(le, on=["Code", "Year"])
for y in (YEAR_START, YEAR_END):
    s = m[m["Year"] == y]
    print(f"{y}: {len(s)} countries, correlation hunger vs life expectancy = {s[VALUE].corr(s['Life expectancy']):.2f}")
s = m[m["Year"] == YEAR_END]
print(f"{YEAR_END}: average life expectancy where >15% undernourished = {s[s[VALUE] > 15]['Life expectancy'].mean():.1f} years, "
      f"where <=2.5% = {s[s[VALUE] <= 2.5]['Life expectancy'].mean():.1f} years")
w = m[m["Year"].isin([YEAR_START, YEAR_END])].pivot(index="Code", columns="Year", values=[VALUE, "Life expectancy"]).dropna()
drop = w[(VALUE, YEAR_START)] - w[(VALUE, YEAR_END)]
gain = w[("Life expectancy", YEAR_END)] - w[("Life expectancy", YEAR_START)]
print(f"Correlation drop in hunger vs gain in life expectancy ({len(w)} countries): {drop.corr(gain):.2f}")
