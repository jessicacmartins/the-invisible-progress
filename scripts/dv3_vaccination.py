"""
DV3 - Vaccination: DTP3 coverage and measles cases by continent, 1990-2021
Data visualization project "The Invisible Progress" - SUPSI 2026-27

Inputs: data/raw/dv3_vaccination/dtp3/share-of-children-immunized-dtp3.csv   (OWID, WHO & UNICEF)
        data/raw/dv3_vaccination/measles/reported-cases-of-measles.csv       (OWID, WHO)
        continents + population via regions.py
Output: data/processed/dv3/dataset.tsv, metadata.txt, flourish_dtp3.csv, flourish_measles.csv,
        flourish_heatmap_dtp3.csv, flourish_heatmap_measles.csv
        assets/dataviz/dv3_vaccination.zip

Run from the project folder:  python3 scripts/dv3_vaccination.py
"""

from pathlib import Path
import sys
import zipfile
import pandas as pd

sys.path.append(str(Path(__file__).resolve().parent))
from regions import continent_weighted_mean, load_continents, load_population, CONTINENTS

PROJECT = Path(__file__).resolve().parent.parent
RAW = PROJECT / "data/raw/dv3_vaccination"
OUT_DIR = PROJECT / "data/processed/dv3"
ZIP_FILE = PROJECT / "assets/dataviz/dv3_vaccination.zip"
YEAR_START, YEAR_END = 1990, 2021
ORDER = ["World"] + CONTINENTS

def period(df):
    return df[df["Year"].between(YEAR_START, YEAR_END)]

# ---------------- DTP3 coverage (%) ----------------
# Step 1 - Load, keep the project period
dtp = period(pd.read_csv(RAW / "dtp3/share-of-children-immunized-dtp3.csv"))
dtp = dtp.rename(columns={"Diphtheria/tetanus/pertussis (DTP3)": "dtp3"})

# Step 2 - World value taken directly from the source (WHO & UNICEF global estimate)
dtp_world = dtp[dtp["Entity"] == "World"][["Year", "dtp3"]].rename(columns={"Year": "year"})
dtp_world.insert(0, "region", "World")

# Step 3 - Continents: population-weighted average of their countries
dtp_cont = continent_weighted_mean(dtp[dtp["Code"].str.len() == 3], "dtp3")
print("DTP3 - lowest population coverage per continent:")
print(dtp_cont.groupby("continent")["coverage"].min().round(3).to_string())
dtp_cont = dtp_cont.rename(columns={"continent": "region"})[["region", "year", "dtp3"]]
dtp_all = pd.concat([dtp_world, dtp_cont], ignore_index=True)

# ---------------- Measles cases per million ----------------
# Step 4 - Load, keep real countries and the project period
mea = period(pd.read_csv(RAW / "measles/reported-cases-of-measles.csv"))
mea = mea.rename(columns={"Measles - number of reported cases": "cases"})
mea = mea[mea["Code"].str.len() == 3].rename(columns={"Code": "code", "Year": "year"})

# Step 5 - Add continent and population; only countries that reported a number that year
mea = (mea.merge(load_continents(), on="code", how="inner")
          .merge(load_population(), on=["code", "year"], how="inner"))

# Step 6 - Sum cases and population of the reporting countries, then cases per million people
def per_million(g):
    return pd.Series({"cases": g["cases"].sum(), "pop": g["population"].sum()})
mea_cont = mea.groupby(["continent", "year"]).apply(per_million).reset_index().rename(columns={"continent": "region"})
mea_world = mea.groupby("year").apply(per_million).reset_index()
mea_world.insert(0, "region", "World")
mea_all = pd.concat([mea_world, mea_cont], ignore_index=True)
mea_all["measles_per_million"] = mea_all["cases"] / mea_all["pop"] * 1e6

# Step 6b - Smooth the measles series with a 3-year average (year before, year, year after),
#           because single outbreaks and reporting gaps make the yearly numbers jump a lot.
#           At the edges (1990 and 2021) only the two available years are used.
mea_all = mea_all.sort_values(["region", "year"])
mea_all["measles_per_million_3yr"] = (mea_all.groupby("region")["measles_per_million"]
                                      .transform(lambda s: s.rolling(3, center=True, min_periods=2).mean()))

# share of each continent's population living in countries that reported (quality check)
allpop = load_population().merge(load_continents(), on="code")
allpop = allpop[allpop["year"].between(YEAR_START, YEAR_END)]
tot = pd.concat([allpop.groupby(["continent", "year"])["population"].sum().reset_index().rename(columns={"continent": "region"}),
                 allpop.groupby("year")["population"].sum().reset_index().assign(region="World")])
mea_all = mea_all.merge(tot, on=["region", "year"])
mea_all["reporting_share"] = mea_all["pop"] / mea_all["population"]
print("Measles - lowest share of population in reporting countries:")
print(mea_all.groupby("region")["reporting_share"].min().round(2).to_string())

# Step 7 - One table: region, year, DTP3 coverage, reported cases, cases per million
out = dtp_all.merge(mea_all[["region", "year", "cases", "measles_per_million", "measles_per_million_3yr"]], on=["region", "year"], how="outer")
out = out.rename(columns={"dtp3": "dtp3_coverage", "cases": "measles_cases"})
out["dtp3_coverage"] = out["dtp3_coverage"].round(1)
out["measles_cases"] = out["measles_cases"].round(0).astype("Int64")
out["measles_per_million"] = out["measles_per_million"].round(1)
out["measles_per_million_3yr"] = out["measles_per_million_3yr"].round(1)
out["region"] = pd.Categorical(out["region"], ORDER, ordered=True)
out = out.sort_values(["region", "year"]).reset_index(drop=True)

# Step 8 - Checks
n = YEAR_END - YEAR_START + 1
assert len(out) == len(ORDER) * n and out.notna().all().all(), "Missing values"
print(f"Clean data: {len(out)} rows = {len(ORDER)} regions x {n} years")

# Step 9 - Save dataset, metadata, Flourish files, zip
OUT_DIR.mkdir(parents=True, exist_ok=True)
out.to_csv(OUT_DIR / "dataset.tsv", sep="\t", index=False)
for col, name in [("dtp3_coverage", "flourish_dtp3.csv"), ("measles_per_million_3yr", "flourish_measles.csv")]:
    w = out.pivot(index="year", columns="region", values=col)[ORDER].reset_index()
    w.to_csv(OUT_DIR / name, index=False)
# Heatmaps (one row per region, one column per year): long tables for Flourish
for col, name in [("dtp3_coverage", "flourish_heatmap_dtp3.csv"), ("measles_per_million_3yr", "flourish_heatmap_measles.csv")]:
    h = out[["region", "year", col]].copy()
    h[col] = h[col].round(0).astype(int)
    h["year_label"] = h["year"].astype(str)  # year as text, shown in the Flourish popup
    # One invisible separator row after "World", so the world row stands apart from the continents.
    # Its value is below every colour step, and that step is white in Flourish.
    sep = pd.DataFrame({"region": [" "], "year": [YEAR_START], col: [0 if col == "dtp3_coverage" else -1], "year_label": [""]})
    # continents in alphabetical order (World first, then the gap)
    h["region"] = h["region"].astype(str)
    rest = h[h["region"] != "World"].sort_values(["region", "year"], kind="stable")
    h = pd.concat([h[h["region"] == "World"], sep, rest], ignore_index=True)
    h.to_csv(OUT_DIR / name, index=False)
(OUT_DIR / "metadata.txt").write_text(f"""Vaccination and measles by continent ({YEAR_START}-{YEAR_END})
-
Data source: Our World in Data - Share of one-year-olds vaccinated against diphtheria, tetanus and pertussis (WHO & UNICEF)
https://ourworldindata.org/grapher/share-of-children-immunized-dtp3
Our World in Data - Reported cases of measles (World Health Organization)
https://ourworldindata.org/grapher/reported-cases-of-measles
Continents and population: Our World in Data
Description: vaccine coverage and measles cases for the world and the 6 continents, {YEAR_START}-{YEAR_END}.
Continent coverage is a population-weighted average of its countries. Measles cases per million use only the countries that reported cases that year.


region
Continent as defined by Our World in Data, or "World"

year
Calendar year

dtp3_coverage
Share of one-year-olds who received three doses of the diphtheria-tetanus-pertussis vaccine, in % (rounded to 1 decimal)

measles_cases
Number of measles cases reported to the World Health Organization

measles_per_million
Reported measles cases per million people (rounded to 1 decimal)

measles_per_million_3yr
3-year average of measles_per_million (year before, year, year after; only 2 years at the edges). This is the value shown in the chart.
""", encoding="utf-8")
with zipfile.ZipFile(ZIP_FILE, "w", zipfile.ZIP_DEFLATED) as z:
    z.write(OUT_DIR / "dataset.tsv", "dataset.tsv")
    z.write(OUT_DIR / "metadata.txt", "metadata.txt")

# Summary for the text
p = out.pivot(index="region", columns="year", values="dtp3_coverage")
q = out.pivot(index="region", columns="year", values="measles_per_million")
print(pd.DataFrame({"dtp3_1990": p[1990], "dtp3_2019": p[2019], "dtp3_2021": p[2021],
                    "measles_pm_1990": q[1990], "measles_pm_2019": q[2019], "measles_pm_2021": q[2021]}).to_string())
