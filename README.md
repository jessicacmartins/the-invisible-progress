SUPSI 2026-27  
Data Visualization course, C-D3202E  
Teacher Giovanni Profeta


# The Invisible Progress
Authors: [Vincenzo Caia](https://github.com/VincenzoCaia), [Jéssica Martins](https://github.com/jessicacmartins), [Marco Oggioni](https://github.com/Marck7788), [Camilla Rossotti](https://github.com/camillarossotti05-dotcom)

[The Invisible Progress](https://jessicacmartins.github.io/the-invisible-progress/)


## Abstract
In 1990 a baby born in the world could expect to live 64 years, and in 2021 almost 71. With this project we wanted to understand where these extra years come from. We started with life expectancy by continent and by country, and then we looked at child mortality, because when many children die very young the average goes down a lot. After that we chose three areas that improved in the same period and that are linked to fewer children dying: vaccination, nutrition and women's education. All the data comes from Our World in Data and covers 1990–2021, and the charts were made in Flourish.


## Introduction
The theme of the course was human beings and progress. When we think about progress we usually think about technology, but one of the biggest changes of the last decades is much simpler: people live longer. This change is slow and almost invisible, it happens a little bit every year and it never really makes the news.

Our questions were:

1. How did life expectancy change between 1990 and 2021, and was it the same on every continent?
2. How much of this change is connected to child mortality?
3. Which areas of progress are linked to fewer children dying?

For the third question we chose vaccination, nutrition and women's education. We also didn't want to show only the good side, so we included the cases where progress stopped or even went backwards, like measles coming back and hunger rising again in the last years.


## Data sources
All the data was downloaded from [Our World in Data](https://ourworldindata.org) (OWID), which collects data from international organizations:

| Topic | Indicator | Original source |
|---|---|---|
| Life expectancy | [Life expectancy at birth](https://ourworldindata.org/grapher/life-expectancy) | UN World Population Prospects 2024 |
| Child mortality | [Under-five mortality rate](https://ourworldindata.org/grapher/child-mortality) | UN Inter-agency Group for Child Mortality Estimation |
| Vaccination | [One-year-olds vaccinated with three doses of DTP](https://ourworldindata.org/grapher/share-of-children-immunized-dtp3) | WHO and UNICEF |
| Measles | [Reported cases of measles](https://ourworldindata.org/grapher/reported-cases-of-measles) | WHO |
| Nutrition | [Share of people who are undernourished](https://ourworldindata.org/grapher/prevalence-of-undernourishment) | FAO |
| Women's education | [Average years of schooling among women](https://ourworldindata.org/grapher/mean-years-of-schooling-female) | UNDP, Human Development Report 2025 |
| Regions and population | [Continents according to OWID](https://ourworldindata.org/grapher/continents-according-to-our-world-in-data), [population by country](https://github.com/owid/co2-data) | Our World in Data |

For the text of the page we also used some studies, linked directly in the page: the WHO study on lives saved by vaccines (2024), WHO data on undernutrition and child deaths, the FAO report on hunger (2025), the WHO page on measles (95% of children need two doses to prevent outbreaks), [Our World in Data on measles vaccination](https://ourworldindata.org/grapher/share-of-children-vaccinated-against-measles) and the study by Gakidou et al. in *The Lancet* (2010) on women's education and child mortality.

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
All the charts were made in [Flourish](https://flourish.studio) and we tried to keep the same style in all of them: the same colour for each continent (tested for colour blindness), the world always as a black dashed line drawn on top of the other lines, the same period and the same font. On the line charts for life expectancy and hunger, 2020–2021 is shaded and marked as COVID-19, and each line has the name of its continent at the end. In the heatmaps, the continents are in alphabetical order. The small line at the top of the page is not a Flourish chart, it is drawn with JavaScript (`assets/script/script.js`) using the world values of the DV1 dataset.

### 1. Life expectancy at birth by continent and by country, 1990–2021
This one is a Flourish story with two views. First a line chart with one line per continent, and then a map of all the countries with a slider to move through the years. Life expectancy went up on every continent, Africa gained the most (+9.6 years) and North America the least (+1.4 years). On the map it is easy to see that the differences between countries are still very big.

[<img src="assets/images/dv1.png" width="800" alt="Life expectancy at birth by continent, 1990–2021">]()

### 2. Child mortality and life expectancy by country, 1990–2021
An animated scatter plot where each circle is a country and its size is the population. Child mortality is on the horizontal axis and life expectancy on the vertical one, so when you press play the circles move up and to the left. The horizontal axis stops at 25%, so the crowded left side is easier to read; a few countries above 25%, mostly in the 1990s, fall outside the chart. In 1990 there were 52 countries where more than 1 child in 10 died before age 5, in 2021 only 7.

[<img src="assets/images/dv2.png" width="800" alt="Child mortality and life expectancy by country, 1990–2021">]()

### 3. Vaccine coverage of one-year-olds and reported measles cases, 1990–2021
Two heatmaps with the same rows (world and the 6 continents) and the same years. At first we made line charts, but the lines crossed all the time and it was really hard to read, so we changed to heatmaps. Each one has its own colour scale because the units are different. The first one gets darker over time (more children vaccinated), the second one gets lighter (fewer measles cases), but it also shows measles coming back around 2018–2019.

[<img src="assets/images/dv3a.png" width="800" alt="Vaccine coverage of one-year-olds, 1990–2021">]()

[<img src="assets/images/dv3b.png" width="800" alt="Reported measles cases per million people, 1990–2021">]()

### 4. Share of people suffering from hunger, 2001–2021
A line chart, but here a line going down is good news. Hunger in the world fell from 12.8% in 2001 to 7.1% in 2017, and after that it started to go up again. In Africa it was already rising since 2015.

[<img src="assets/images/dv4.png" width="800" alt="Share of people suffering from hunger, 2001–2021">]()

### 5. Average years of schooling of women, 1990–2021
A line chart with the average years of school of women aged 25 and older. Here all the lines go up, and the world average went from 5.4 to 8.4 years.

[<img src="assets/images/dv5.png" width="800" alt="Average years of schooling of women, 1990–2021">]()

## Key findings
- Life expectancy went up on every continent between 1990 and 2021, and the continents that started lowest were the ones that gained the most.
- A big part of this comes from fewer children dying before age 5. The countries where child mortality fell the most also gained the most years of life (correlation 0.81).
- In the same period more children were vaccinated, fewer people went hungry and women spent more years at school. The link with child mortality is very clear for education: in 2021, 6.8% of children died before age 5 in countries where women had less than 5 years of school, and only 1.0% where they had 10 years or more.
- But progress is not guaranteed. Measles came back where too few children were vaccinated, and hunger has been going up again since 2017.


## Next steps
Our charts compare countries and continents, so they show relationships, not causes. Income, clean water and access to medicine also matter, and we did not include them. The continent values are averages and hide big differences between countries.

Some ideas to continue the project:

- Look at other areas, like clean water and sanitation, or access to doctors.
- Update the charts with the years after 2021, to see if measles and hunger keep going up.
