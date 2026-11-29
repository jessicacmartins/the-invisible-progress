SUPSI 2026-27  
Data Visualization course, C-D3202E  
Teacher Giovanni Profeta


# The Invisible Progress
Authors: [Vincenzo Caia](https://github.com/USERNAME), [Jéssica Martins](https://github.com/jessicacmartins), [Marco Oggioni](https://github.com/USERNAME), [Camilla Rossotti](https://github.com/USERNAME)

[The Invisible Progress](https://jessicacmartins.github.io/the-invisible-progress/)


## Abstract
In 1990 a baby born in the world could expect to live 64 years. In 2021 the number was 70.9. This project looks at where these extra years come from. We start with life expectancy by continent and by country, then look at child mortality, which explains a big part of the change. After that we look at three areas of progress that are linked to fewer children dying: vaccination, nutrition and women's education. The data comes from Our World in Data and covers 1990–2021. The charts were made with Flourish and are put together in one web page.


## Introduction
Life expectancy is one of the simplest ways to measure human progress, but the change is slow and easy to miss. It does not make the news, because it happens a little bit every year.

Our questions were:

1. How did life expectancy change between 1990 and 2021, and was the change the same on every continent?
2. How much of this change is connected to child mortality?
3. Which areas of progress are linked to fewer children dying? We chose vaccination, nutrition and women's education.

We also wanted to show the cases where progress stopped or went backwards, like the return of measles and the rise of hunger in the last years.


## Data sources
All the data was downloaded from [Our World in Data](https://ourworldindata.org) (OWID), which collects data from international organizations:

| Topic | Indicator | Original source |
|---|---|---|
| Life expectancy | [Life expectancy at birth](https://ourworldindata.org/grapher/life-expectancy) | UN World Population Prospects 2024 |
| Child mortality | [Under-five mortality rate](https://ourworldindata.org/grapher/child-mortality) | UN Inter-agency Group for Child Mortality Estimation |
| Vaccination | [One-year-olds vaccinated with three doses of DTP](https://ourworldindata.org/grapher/share-of-children-immunized-dtp3) | WHO and UNICEF |
| Measles | Reported cases of measles | WHO |
| Nutrition | [Share of people who are undernourished](https://ourworldindata.org/grapher/prevalence-of-undernourishment) | FAO |
| Women's education | [Average years of schooling among women](https://ourworldindata.org/grapher/mean-years-of-schooling-female) | UNDP, Human Development Report 2025 |
| Regions and population | Continents according to OWID, population by country | Our World in Data |

For the text of the page we also used some studies, linked directly in the page: the WHO study on lives saved by vaccines (2024), WHO data on undernutrition and child deaths, the FAO report on hunger (2025) and the study by Gakidou et al. in *The Lancet* (2010) on women's education and child mortality.

[Main datasource](https://ourworldindata.org)


## Data pre-processing
Each chart has its own Python script in the `scripts/` folder (`dv1_life_expectancy.py` to `dv5_women_education.py`). The steps are almost the same in every script:

1. Load the raw OWID file and keep only the years 1990–2021. This is the period that all datasets have in common. The hunger data only starts in 2001.
2. Take the World values directly from the source.
3. Calculate the values for the 6 continents (Africa, Asia, Europe, North America, South America, Oceania) from the country data.
4. Check the result (no missing years, enough countries with data) and save a clean `dataset.tsv` with a `metadata.txt`, zipped together for download.

OWID files mix countries, continents and income groups in the same table, so we kept only the rows with a 3-letter country code. Continents are not a simple average: a big country like India should count more than Bhutan. That's why every continent is an average weighted by population. This part is shared by all the scripts, in `scripts/regions.py`:

```Python
def continent_weighted_mean(df, value_col, code_col="Code", year_col="Year"):
    d = df.rename(columns={code_col: "code", year_col: "year"})
    d = d.merge(load_continents(), on="code", how="inner")
    d = d.merge(load_population(), on=["code", "year"], how="inner")
    d = d.dropna(subset=[value_col])
    d["weighted"] = d[value_col] * d["population"]
    g = d.groupby(["continent", "year"]).agg(weighted=("weighted", "sum"),
                                             population=("population", "sum"))
    return (g["weighted"] / g["population"]).reset_index(name=value_col)
```

For measles we added up the cases of each continent and divided by its population, to get cases per million people. The numbers jump a lot from one year to the next, so we used a 3-year average.

Women's education needed one more step. Some countries only have data from around 2000 (Ethiopia, for example). With a normal average, Africa showed a false drop in 2000, only because new countries entered the data. To avoid this, we built the continent lines backwards from 2021, using for each year only the change in the countries that have data in both years.

Some Flourish templates need the data in a wide table (one column per region), so the scripts also save a `flourish_*.csv` file. The `dataset.tsv` in the download zip stays in the long format.

The numbers we quote in the text that are not in the charts (for example the correlations, or child mortality by years of school of women) are also calculated in the scripts and printed when they run. The full code of every step is in the `scripts/` folder.


## Data visualizations
All the charts were made with [Flourish](https://flourish.studio) and use the same style: the same colours for each continent (tested for colour blindness), World as a black dashed line, the same period and the same font. On the line charts, 2020–2021 is shaded and labelled COVID-19. The line in the header of the page is not a Flourish chart: it is drawn with JavaScript (`assets/script/script.js`) using the World values of the DV1 dataset.

### 1. Life expectancy at birth by continent and by country, 1990–2021
A Flourish story with two views. The first is a line chart with one line per continent. The second is a map of the countries, with a slider to move through the years. Life expectancy increased on every continent, most in Africa (+9.6 years) and least in North America (+1.4 years). The map shows that the differences between countries are still big.

[<img src="assets/images/dv1.png" width="800" alt="Life expectancy at birth by continent, 1990–2021">]()

### 2. Child mortality and life expectancy by country, 1990–2021
An animated scatter plot: each circle is a country, the size is its population. Child mortality is on the horizontal axis and life expectancy on the vertical one. When you press play, the circles move up and to the left. In 1990, in 52 countries more than 1 child in 10 died before age 5. In 2021 there were 7.

[<img src="assets/images/dv2.png" width="800" alt="Child mortality and life expectancy by country, 1990–2021">]()

### 3. Vaccine coverage of one-year-olds and reported measles cases, 1990–2021
Two heatmaps with the same rows (World and the 6 continents) and the same years. We first tried line charts, but the lines crossed all the time and were hard to read. The heatmaps have separate colour scales because the units are different. The first one gets darker over time (more children vaccinated). The second gets lighter (fewer measles cases), but shows that measles came back around 2018–2019.

[<img src="assets/images/dv3a.png" width="800" alt="Vaccine coverage of one-year-olds, 1990–2021">]()

[<img src="assets/images/dv3b.png" width="800" alt="Reported measles cases per million people, 1990–2021">]()

### 4. Share of people suffering from hunger, 2001–2021
A line chart. Here a line going down means progress. Hunger in the world fell from 12.8% in 2001 to 7.1% in 2017, but went up again after that, and in Africa it was already rising from 2015.

[<img src="assets/images/dv4.png" width="800" alt="Share of people suffering from hunger, 2001–2021">]()

### 5. Average years of schooling of women, 1990–2021
A line chart with the average years of school of women aged 25 and older. Every continent goes up. The world average went from 5.4 to 8.4 years.

[<img src="assets/images/dv5.png" width="800" alt="Average years of schooling of women, 1990–2021">]()


## Key findings
- Life expectancy increased on every continent between 1990 and 2021. The continents that started lowest gained the most.
- A big part of this increase comes from fewer children dying before age 5. Countries where child mortality fell the most also gained the most years of life (correlation 0.81).
- In the same period, more children were vaccinated, fewer people went hungry and women spent more years at school. In 2021, 6.8% of children died before age 5 in countries where women had less than 5 years of school, against 1.0% where they had 10 years or more.
- Progress is not guaranteed. Measles came back where vaccination dropped, and hunger has been rising again since 2017.


## Next steps
Our charts compare countries and continents, so they show relationships, not causes. Income, clean water and access to medicine also matter, and we did not include them. The continent values are averages and hide big differences between countries.

Some ideas to continue the project:

- Look at other areas, like clean water and sanitation, or access to doctors.
- Update the charts with the years after 2021, to see if measles and hunger keep going up.
