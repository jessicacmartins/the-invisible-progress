"""
DV1 - Life expectancy by continent, 1990-2021
Data visualization project "The Invisible Progress" - SUPSI 2026-27

Inputs: data/raw/dv1_life_expectancy/life-expectancy.csv   (OWID, life expectancy by country)
        data/raw/continents/...csv                         (OWID, country -> continent)
        data/raw/population/owid-co2-data.csv              (OWID, population by country)
Output: data/processed/dv1/dataset.tsv
        data/processed/dv1/metadata.txt
        assets/dataviz/dv1_life_expectancy.zip   (dataset + metadata, linked on the web page)

Run from the project folder:  python3 scripts/dv1_life_expectancy.py
"""

from pathlib import Path
import sys
import zipfile
import pandas as pd

sys.path.append(str(Path(__file__).resolve().parent))
from regions import continent_weighted_mean, CONTINENTS

PROJECT = Path(__file__).resolve().parent.parent
RAW_FILE = PROJECT / "data/raw/dv1_life_expectancy/life-expectancy.csv"
OUT_DIR = PROJECT / "data/processed/dv1"
ZIP_FILE = PROJECT / "assets/dataviz/dv1_life_expectancy.zip"

YEAR_START, YEAR_END = 1990, 2021  # common period for the whole project
VALUE = "Life expectancy"

# Step 1 - Load the raw data (countries, regions and income groups mixed together)
df = pd.read_csv(RAW_FILE)
print(f"Raw data: {df.shape[0]} rows, years {df['Year'].min()}-{df['Year'].max()}")

# Step 2 - Keep only the project period
df = df[df["Year"].between(YEAR_START, YEAR_END)]

# Step 3 - World average: taken directly from the source (row "World")
world = df[df["Entity"] == "World"][["Year", VALUE]]
world = world.rename(columns={"Year": "year", VALUE: "life_expectancy"})
world.insert(0, "region", "World")

# Step 4 - Continents: population-weighted average of the countries of each continent
#          (only real countries: rows with a 3-letter country code)
countries = df[df["Code"].str.len() == 3]
cont = continent_weighted_mean(countries, VALUE)
print("Lowest population coverage per continent:")
print(cont.groupby("continent")["coverage"].min().round(3))
assert (cont["coverage"] > 0.98).all(), "Too many countries without data"
cont = cont.rename(columns={"continent": "region", VALUE: "life_expectancy"})
cont = cont[["region", "year", "life_expectancy"]]

# Step 5 - Put world + continents together, round to 1 decimal, sort
out = pd.concat([world, cont], ignore_index=True)
out["life_expectancy"] = out["life_expectancy"].round(1)
order = {r: i for i, r in enumerate(["World"] + CONTINENTS)}
out = out.sort_values(["region", "year"], key=lambda s: s.map(order) if s.name == "region" else s)
out = out.reset_index(drop=True)

# Step 6 - Quality checks
n_years = YEAR_END - YEAR_START + 1
assert out["life_expectancy"].notna().all(), "Missing values found"
assert (out.groupby("region").size() == n_years).all(), "A region misses some years"
print(f"Clean data: {out.shape[0]} rows = {out['region'].nunique()} regions x {n_years} years")

# Step 7 - Country-level table for the map view (same years, same continents)
from regions import load_continents
countries_out = (
    countries.merge(load_continents(), left_on="Code", right_on="code", how="inner")
             .rename(columns={"Entity": "country", "Code": "iso_code", "Year": "year",
                              VALUE: "life_expectancy"})
             [["country", "iso_code", "continent", "year", "life_expectancy"]]
)
countries_out["life_expectancy"] = countries_out["life_expectancy"].round(1)
countries_out = countries_out.sort_values(["country", "year"]).reset_index(drop=True)
assert countries_out["life_expectancy"].notna().all(), "Missing values in country data"
print(f"Country data: {countries_out['country'].nunique()} countries, {len(countries_out)} rows")

# Step 8 - Save datasets (TSV, as in the course template) + metadata
OUT_DIR.mkdir(parents=True, exist_ok=True)
out.to_csv(OUT_DIR / "dataset.tsv", sep="\t", index=False)
countries_out.to_csv(OUT_DIR / "dataset_countries.tsv", sep="\t", index=False)

metadata = f"""Life expectancy by continent ({YEAR_START}-{YEAR_END})
-
Data source: Our World in Data - Life expectancy (UN World Population Prospects 2024 and others)
https://ourworldindata.org/grapher/life-expectancy
Continents and population: Our World in Data
https://ourworldindata.org/grapher/continents-according-to-our-world-in-data
https://github.com/owid/co2-data
Description: period life expectancy at birth for the 6 continents and the world average, {YEAR_START}-{YEAR_END}.
Continent values are population-weighted averages of their countries.
Files: dataset.tsv (continents + world, line chart) and dataset_countries.tsv (countries, map).


--- dataset.tsv ---

region
Continent as defined by Our World in Data, or "World" for the global average

year
Calendar year

life_expectancy
Period life expectancy at birth, in years (rounded to 1 decimal). Number of years a newborn would live if the death rates of that year stayed the same for its whole life.


--- dataset_countries.tsv ---

country
Country name

iso_code
ISO 3166-1 alpha-3 country code (used by Flourish to place the country on the map)

continent
Continent as defined by Our World in Data

year
Calendar year

life_expectancy
Period life expectancy at birth, in years (rounded to 1 decimal)
"""
(OUT_DIR / "metadata.txt").write_text(metadata, encoding="utf-8")

# Step 8b - Wide version for Flourish (one column per region), used only to build the chart
wide = out.pivot(index="year", columns="region", values="life_expectancy")
wide = wide[["World"] + CONTINENTS].reset_index()
wide.to_csv(OUT_DIR / "flourish_lines.csv", index=False)

# Step 8c - Wide country table for the Flourish map (one column per year)
map_wide = countries_out.pivot(index=["iso_code", "country"], columns="year",
                               values="life_expectancy").reset_index()
map_wide.columns = [str(c) for c in map_wide.columns]
map_wide.to_csv(OUT_DIR / "flourish_map.csv", index=False)

# Step 9 - Zip datasets + metadata for the download link on the web page
ZIP_FILE.parent.mkdir(parents=True, exist_ok=True)
with zipfile.ZipFile(ZIP_FILE, "w", zipfile.ZIP_DEFLATED) as z:
    z.write(OUT_DIR / "dataset.tsv", "dataset.tsv")
    z.write(OUT_DIR / "dataset_countries.tsv", "dataset_countries.tsv")
    z.write(OUT_DIR / "metadata.txt", "metadata.txt")

# Summary: change between first and last year
s = out.pivot(index="region", columns="year", values="life_expectancy")
s["gain"] = (s[YEAR_END] - s[YEAR_START]).round(1)
print(s[[YEAR_START, 2019, YEAR_END, "gain"]].sort_values("gain", ascending=False))
