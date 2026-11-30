"""
DV2 - Child mortality vs life expectancy by country, 1990-2021
Data visualization project "The Invisible Progress" - SUPSI 2026-27

Inputs: data/raw/dv2_child_mortality/child-mortality.csv  (OWID, under-five mortality rate)
        data/raw/dv1_life_expectancy/life-expectancy.csv  (OWID, life expectancy)
        data/raw/continents/...csv, data/raw/population/owid-co2-data.csv (via regions.py)
Output: data/processed/dv2/dataset.tsv, metadata.txt, flourish_scatter.csv
        assets/dataviz/dv2_child_mortality.zip

Run from the project folder:  python3 scripts/dv2_child_mortality.py
"""

from pathlib import Path
import sys
import zipfile
import pandas as pd

sys.path.append(str(Path(__file__).resolve().parent))
from regions import load_continents, load_population, CONTINENTS

PROJECT = Path(__file__).resolve().parent.parent
CM_FILE = PROJECT / "data/raw/dv2_child_mortality/child-mortality.csv"
LE_FILE = PROJECT / "data/raw/dv1_life_expectancy/life-expectancy.csv"
OUT_DIR = PROJECT / "data/processed/dv2"
ZIP_FILE = PROJECT / "assets/dataviz/dv2_child_mortality.zip"
YEAR_START, YEAR_END = 1990, 2021

# Step 1 - Load both raw files
cm = pd.read_csv(CM_FILE)
le = pd.read_csv(LE_FILE)
print(f"Raw: child mortality {cm.shape[0]} rows, life expectancy {le.shape[0]} rows")

# Step 2 - Keep real countries (3-letter code) and the project period
def countries_only(df):
    return df[(df["Code"].str.len() == 3) & df["Year"].between(YEAR_START, YEAR_END)]
cm = countries_only(cm).rename(columns={"Under-five mortality rate (selected)": "child_mortality"})
le = countries_only(le).rename(columns={"Life expectancy": "life_expectancy"})

# Step 3 - Join the two indicators: one row per country and year, both values present
df = cm.merge(le[["Code", "Year", "life_expectancy"]], on=["Code", "Year"], how="inner")

# Step 4 - Add continent and population (for the size of the points)
df = (df.rename(columns={"Entity": "country", "Code": "iso_code", "Year": "year"})
        .merge(load_continents(), left_on="iso_code", right_on="code", how="inner")
        .merge(load_population(), on=["code", "year"], how="inner")
        .drop(columns=["code"]))

# Step 5 - Keep only countries with all 32 years (so the animation never has gaps)
n_years = YEAR_END - YEAR_START + 1
complete = df.groupby("iso_code")["year"].nunique()
dropped = sorted(df.loc[df["iso_code"].isin(complete[complete < n_years].index), "country"].unique())
df = df[df["iso_code"].isin(complete[complete == n_years].index)]
print(f"Dropped (incomplete years): {dropped}")

# Step 6 - Round and order columns
df["child_mortality"] = df["child_mortality"].round(2)
df["life_expectancy"] = df["life_expectancy"].round(1)
df["population"] = df["population"].round(0).astype("int64")
df = df[["country", "iso_code", "continent", "year", "child_mortality", "life_expectancy", "population"]]
df = df.sort_values(["country", "year"]).reset_index(drop=True)

# Step 7 - Quality checks
assert df.notna().all().all(), "Missing values"
assert set(df["continent"]) <= set(CONTINENTS)
print(f"Clean data: {df['country'].nunique()} countries x {n_years} years = {len(df)} rows")

# Step 8 - Save dataset + metadata + Flourish file
OUT_DIR.mkdir(parents=True, exist_ok=True)
df.to_csv(OUT_DIR / "dataset.tsv", sep="\t", index=False)
df.to_csv(OUT_DIR / "flourish_scatter.csv", index=False)
(OUT_DIR / "metadata.txt").write_text(f"""Child mortality and life expectancy by country ({YEAR_START}-{YEAR_END})
-
Data source: Our World in Data - Child mortality rate (Gapminder 2015; UN Inter-agency Group for Child Mortality Estimation 2025)
https://ourworldindata.org/grapher/child-mortality
Our World in Data - Life expectancy (UN World Population Prospects 2024 and others)
https://ourworldindata.org/grapher/life-expectancy
Continents and population: Our World in Data
Description: one row per country and year, {YEAR_START}-{YEAR_END}. Only countries with data for every year are included.


country
Country name

iso_code
ISO 3166-1 alpha-3 country code

continent
Continent as defined by Our World in Data

year
Calendar year

child_mortality
Under-five mortality rate: share of newborns who die before reaching the age of five, in % (deaths per 100 live births)

life_expectancy
Period life expectancy at birth, in years (rounded to 1 decimal)

population
Total population of the country in that year
""", encoding="utf-8")

with zipfile.ZipFile(ZIP_FILE, "w", zipfile.ZIP_DEFLATED) as z:
    z.write(OUT_DIR / "dataset.tsv", "dataset.tsv")
    z.write(OUT_DIR / "metadata.txt", "metadata.txt")

# Summary for the text: change 1990 -> 2021 per country
w = df.pivot(index="country", columns="year", values=["child_mortality", "life_expectancy"])
chg = pd.DataFrame({
    "cm_drop": w[("child_mortality", YEAR_START)] - w[("child_mortality", YEAR_END)],
    "le_gain": w[("life_expectancy", YEAR_END)] - w[("life_expectancy", YEAR_START)],
})
print(f"Correlation (drop in child mortality vs gain in life expectancy, by country): {chg.corr().iloc[0,1]:.2f}")
for y in (YEAR_START, YEAR_END):
    s = df[df.year == y]
    print(y, "countries where >10% of children die before 5:", (s.child_mortality > 10).sum(),
          "| correlation CM vs LE:", round(s[["child_mortality", "life_expectancy"]].corr().iloc[0, 1], 2))
