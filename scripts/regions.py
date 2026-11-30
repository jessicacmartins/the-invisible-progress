"""
Shared helper: group country data into the 6 OWID continents.
Used by every visualization of the project, so all charts use the same regions.

Continents: Africa, Asia, Europe, North America, South America, Oceania
(as defined by Our World in Data).
"""

from pathlib import Path
import pandas as pd

PROJECT = Path(__file__).resolve().parent.parent
CONTINENTS_FILE = PROJECT / "data/raw/continents/continents-according-to-our-world-in-data.csv"
POPULATION_FILE = PROJECT / "data/raw/population/owid-co2-data.csv"

CONTINENTS = ["Africa", "Asia", "Europe", "North America", "South America", "Oceania"]


def load_continents():
    """Table: country code -> continent."""
    c = pd.read_csv(CONTINENTS_FILE)
    c = c.rename(columns={"Code": "code", "World region according to OWID": "continent"})
    return c.dropna(subset=["code"])[["code", "continent"]]


def load_population():
    """Table: country code, year -> population (Our World in Data)."""
    p = pd.read_csv(POPULATION_FILE, usecols=["iso_code", "year", "population"])
    p = p.rename(columns={"iso_code": "code"})
    return p.dropna(subset=["code", "population"])


def continent_weighted_mean(df, value_col, code_col="Code", year_col="Year"):
    """
    Population-weighted average of `value_col` for each continent and year.
    Big countries count more than small ones (e.g. India counts more than Bhutan).

    Returns columns: continent, year, <value_col>, coverage
    coverage = share of the continent's population that has data (1.0 = all countries).
    """
    d = df.rename(columns={code_col: "code", year_col: "year"})
    d = d.merge(load_continents(), on="code", how="inner")
    d = d.merge(load_population(), on=["code", "year"], how="inner")

    # total population of each continent (all countries, with or without data)
    allpop = load_population().merge(load_continents(), on="code", how="inner")
    total_pop = allpop.groupby(["continent", "year"])["population"].sum()
    d = d.dropna(subset=[value_col])
    d["weighted"] = d[value_col] * d["population"]
    g = d.groupby(["continent", "year"]).agg(weighted=("weighted", "sum"),
                                             population=("population", "sum"))
    out = pd.DataFrame({
        value_col: g["weighted"] / g["population"],
        "coverage": g["population"] / total_pop.loc[g.index],
    }).reset_index()
    return out


def continent_sum(df, value_col, code_col="Code", year_col="Year"):
    """Sum of `value_col` (e.g. number of cases) for each continent and year."""
    d = df.rename(columns={code_col: "code", year_col: "year"})
    d = d.merge(load_continents(), on="code", how="inner")
    return d.groupby(["continent", "year"])[value_col].sum().reset_index()
