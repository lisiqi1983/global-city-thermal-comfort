# Travel outdoors and relocation preferences

The travel ranking asks how often someone can plan a comfortable outing in the scored urban area. The annual relocation ranking describes an environmental preference for a person moving from lower elevation. Its three inputs are outdoor opportunities, fine-particle exposure and elevation. Housing, healthcare, employment and other aspects of relocation fall outside its scope. [Explore the rankings](https://lisiqi1983.github.io/global-city-thermal-comfort/outdoor.html) · [Data and rebuild instructions](data/outdoor/README.md)

The default view counts opportunities for an outing. The optional [whole-day comfort](#whole-day-comfort) view scores the entire activity day and reports how often three-day trips included mild, nearly dry hours.

## What counts as a day outdoors?

At each weather grid point, look for continuous periods of 2, 3 and 4 hours on each local date. Every hour in the outing must have a Universal Thermal Climate Index (UTCI) between 13 and 26°C inclusive, the comfort band of Dr. Li’s thermal ranking. A day with only a two-hour opportunity earns one third of a point. A four-hour opportunity earns a full point. Pool the days in the calendar month or entire reference period before taking the percentage. If the fractions of complete days with each duration are P₂, P₃ and P₄, the outdoor score O is 100 × (P₂ + P₃ + P₄) / 3. The separate two-hour day count gives the number of observed qualifying days per typical year or calendar month.

| Rain setting | Requirement throughout the outing |
| --- | --- |
| Dry throughout | Each hour has less than 0.1 mm of liquid rain. |
| Passing showers, the published default | Every hour has less than 0.5 mm. At least half of the hours have less than 0.1 mm, and no two consecutive hours reach 0.1 mm. |
| Light rain throughout is acceptable | Each hour has less than 0.5 mm. |

For example, four hours with 0.2, 0, 0.2 and 0 mm qualify for the default setting. Four hours with 0.2, 0.2, 0 and 0 mm have the same accumulated rain, but the two consecutive wet hours interrupt the outing. Liquid precipitation is total precipitation less the water equivalent of snowfall, floored at zero. Hourly area averages can smooth a brief downpour. The rain thresholds, the three durations and their equal weights are choices for this ranking.

The activity day runs from 07:00 through 21:59 in each city's civil time zone. In fractional-offset zones, source-hour UTCI and precipitation are weighted by their overlap with the local clock hour. Every contributing source interval must pass the validity checks. Daylight mode also requires the sun's centre to be above the horizon at each local interval midpoint. This describes daylight under both clear and cloudy skies. Results cover 2006–2025. [Weather inputs and UTCI](METHODS.md#weather-and-local-time) · [NOAA solar position equations](https://gml.noaa.gov/grad/solcalc/solareqns.PDF)

Cold rain and prolonged wet spells appear as diagnostics. A cold-rain hour has UTCI below 13°C and at least 0.1 mm of liquid rain. A wet spell contains three or more consecutive days, each with at least six wet activity hours and no qualifying two-hour outing in the default setting. Count the days in the spell, including a spell that crosses a month boundary. The score already accounts for lost outings. The diagnostics help a reader distinguish cities with frequent short showers from cities with several days of cold rain.

## Exposure to PM₂.₅

Use the mean of the five annual PM₂.₅ concentrations from 2020 through 2024 at each resident grid cell. The period represents recent long-term exposure and stays fixed when a reader selects a different weather period. It is the latest five-year span in the SatPM V6.GL.03 series. C is measured in µg/m³. The ranking assigns the air score A = 100 × 1.095^(−max(C − 5, 0) / 10). For C of 5, 15 and 25 µg/m³, this gives 100, 91.3 and 83.4 points. [SatPM V6.GL.03 data and attribution](https://www.satpm.org/v6-gl-03)

The 5 µg/m³ reference is the WHO annual guideline. A systematic review pooling 52 studies found a relative risk for all-cause mortality of 1.095 per additional 10 µg/m³ (95% confidence interval 1.064–1.127), with substantial variation between studies. The project chose to cap the score at the guideline and use the reciprocal of this pooled relative risk to set its slope. The points express a preference for lower long-term exposure. They do not predict a person's health or lifespan. [WHO global air quality guidelines](https://www.who.int/publications/i/item/9789240034433) · [Orellano et al., 2024, Table 1](https://doi.org/10.3389/ijph.2024.1607683)

## Elevation at the places people live

Apply F = 1 through 2,000 m. Between 2,000 and 5,100 m, use F = [D(2000) / D(h)]^b, with D(h) = 0.95 + 0.05 exp[0.65(h − 2500)/1000] and h in metres. Use b = ln(36.62/46.84) / ln[D(0)/D(4100)], approximately 1.9155. The fitted shape reflects published resting oxygen saturation medians by elevation. A longitudinal study of 29 lowland men after two years at 4,100 m supplies the aerobic-capacity calibration. Each city's mix of resident elevations enters the calculation. Attractions and a traveller's itinerary can be at different elevations from the sampled area. [Peruvian oxygen-saturation study](https://doi.org/10.1136/thoraxjnl-2017-210598) · [Colombian oxygen-saturation study](https://doi.org/10.3389/fphys.2026.1956566) · [Dua and Sen Gupta, Table III](https://ijpp.com/IJPP%20archives/1980_24_1/15-24.pdf)

The starting point is a scoring choice informed by a study of 128 acclimatized male mountain guides. Between 600 and 2,000 m their maximum oxygen uptake declined, while at a fixed workload of 100 W heart rate and blood lactate did not increase. The project uses F once for travel and squares it to express a stronger preference for lower elevation when relocating. At 4,000 m these multipliers are about 0.836 and 0.699. The study population and physiological outcomes limit medical interpretation, particularly for new arrivals. Cells above 5,100 m fall outside the calibrated range. [Pühringer et al., altitude and exercise in mountain guides](https://pubmed.ncbi.nlm.nih.gov/34939827/)

## How the four components add up

Score each occupied population cell first. With outdoor score O, air score A and elevation factor F in that cell, travel earns T = O × F and relocation earns M = (0.8O + 0.2A) × F². Average the products using resident populations in the study footprint. A product of citywide averages can give a different result. The 80/20 split and the squared elevation term express the author's relocation preferences.

Let H be the score for 2-, 3- and 4-hour windows using the same clock, daylight rule and temperature band before applying the rain condition. The chart reports losses in points out of 100. The four columns sum to the difference between 100 and the score, before rounding.

| Score | Thermal opportunity | Rain | Air | Elevation |
| --- | ---: | ---: | ---: | ---: |
| Travel | 100 − H | H − O | 0 | O − T |
| Relocation | 0.8(100 − H) | 0.8(H − O) | 0.2(100 − A) | 0.8O + 0.2A − M |

For an area at 4,000 m with H = 95, O = 90 and A = 70, relocation earns about 60.2 points. The losses are 4.0 from thermal opportunity, 4.0 from rain, 6.0 from air and 25.8 from elevation. These terms allocate points within the model. In daylight mode, a short winter day can limit H even if the air feels mild.

## Coverage and rank

All positive-weight weather cells must have a valid denominator, and at least 90% of population-weighted days in the selected period must have a complete 15-hour activity window. This is a publication rule. A missing PM₂.₅ input affects relocation. An unavailable elevation factor affects both official profiles. Where relocation has uncertain inputs, the data table gives bounds using the full population denominator. Only cities with a point score receive a rank. Sort the unrounded scores within the chosen period and scenario; exact ties share the lowest numerical rank for that tied group.

## Reference rankings and personal preferences

In [Custom](https://lisiqi1983.github.io/global-city-thermal-comfort/custom/), choose **Outdoor opportunities**. **Travel** selects passing showers and elevation. **Relocation** also selects air quality, giving it 20% weight and applying F² where elevation is included. Switching these profiles keeps the band, duration and dates. **Restore** returns to the 13–26°C reference, all months of 2006–2025 and the equally weighted durations. The reference label appears only when every setting matches a published annual profile. Other settings describe a personal scenario. A city's population weights and PM₂.₅ reference years stay fixed.

For a personal outing, select a lower limit of 6–22°C, an upper limit of 18–30°C and a gap of at least 3°C. Both thresholds are inclusive, in 0.5°C increments. Shared values between steps are mapped to the nearest supported range and the page shows the applied values. A single duration gives 100 × P₂, 100 × P₃ or 100 × P₄. Turning off rain keeps only the thermal test. Otherwise all requirements must hold in the **same** continuous period. Each grid retains its own denominator of complete days. Changing the weather period sums counts before taking ratios.

Research supports considering the **duration** of rain. A [survey of summer visitors in Athens](https://doi.org/10.3390/atmos13020282) measured preferences for daily rainfall duration. A [study of urban activity in China](https://doi.org/10.5194/nhess-23-317-2023) examined intensity, duration and timing. Neither establishes a universal cutoff for an outing. The 13°C lower bound, shower limits, three durations, equal weights and environmental profiles are project choices. They can be reproduced separately from the [UTCI thermal stress categories](https://utci.org/resources/utci_poster.pdf).

Hourly thermal comfort uses cold and heat penalties. A histogram of individual hours cannot identify a continuous outing. For example, four qualifying hours separated by unsuitable hours give no two-hour opportunity. The [whole-day travel and relocation rankings](#whole-day-comfort) use a separate scoring method and remain fixed reference views. [Data layout and reproduction](data/outdoor/README.md#custom-outing-counts)

## Coverage in this release

The 689 urban areas contain 268,386 occupied 1 km cells, counting each cell within its own study footprint. All have five consecutive years of 0.01° SatPM estimates and an elevation factor within the calibrated range. Both annual rankings therefore cover 689 areas. Of the 8,268 city and calendar-month combinations, 8,267 meet the weather rule. Ahvaz (listed as Ahwaz), Iran, has 89.5% complete resident-days in July. Its July row reports this coverage and leaves the travel scores and rank blank.

Across the cities, the median absolute difference between resident-weighted PM₂.₅ at 0.01° and 0.1° is 0.89 µg/m³ for the same five years. The 95th percentile is 3.22 µg/m³. The annual CSV includes relocation estimates under the coarser resolution and a longer historical exposure average for comparison. The source terrain spans −376 to 4,266 m after the single coastal correction documented in the [source notes](SOURCES.md#outdoor-travel-and-relocation-inputs).

The sensitivity to rain can be much larger. Cali, Colombia moves from 505th when outings must stay dry to 93rd when light rain throughout an outing is acceptable, using the same 07:00–22:00 clock in both comparisons. The default passing-shower setting is intermediate. The travel table lets readers compare all three using the city and dates that interest them. [Annual scores for every scenario](data/outdoor/annual.csv) · [Upstream file URLs and SHA-256 checksums](data/outdoor/source_manifest.csv)

Clock choice also matters. Under the passing-shower rule, Malang, Indonesia ranks 48th for 07:00–22:00 outings and 642nd when all outing hours must fall in daylight. A visitor planning evening activities can use the former, while the latter is more relevant to a daytime visit. A leading score for a coastal city such as Lima describes comfortable outing windows. Even the daylight setting can count overcast hours; a preference for clear skies would require a separate measure.

## Whole-day comfort

[Annual results](data/outdoor/comfort/annual.csv) · [Calendar-month results](data/outdoor/comfort/monthly.csv) · [Field definitions, coverage and rebuild instructions](data/outdoor/comfort/README.md)

How comfortable is the rest of the day if you find four good hours for a walk? This view keeps the [Dr. Li thermal penalty](METHODS.md#dr-lis-13c-annual-ranking) for **every hour from 07:00 to 22:00 local time**. Travel and relocation differ in how much rain people can avoid. Both use the same 689 urban areas and local dates from 2006 through 2025 as the default view.

### Rain and timing

For each hour, subtract the water equivalent of snowfall from total precipitation at each weather grid point, floor at zero and take the population-weighted mean across the urban area. This gives one regional liquid rain rate `r` in mm/h. At each grid point, use its own UTCI `u` in °C to calculate the extra cost of cold rain. Here `clip` limits a value to the stated interval.

```text
x = clip((r − 0.1) / 2.4, 0, 1)
b(x) = mean of x / (a + (1 − a)x) for a = 0.60, 0.32, 0.30
q = b(x) × (1 + clip((13 − u) / 13, 0, 1))
```

Rain up to and including 0.1 mm/h has zero cost. At 2.5 mm/h or more the cost reaches one penalty unit at 13°C or warmer, 1.5 units at 6.5°C and two units at 0°C or colder. Warming above 13°C leaves the rain cost unchanged. The thermal term already accounts for heat.

| Schedule | Daily rain cost, in penalty units |
| --- | --- |
| Travel | Average `q` in each of the 12 four-hour windows starting on the hour from 07:00 through 18:00. Take the lowest mean. |
| Travel with limited flexibility | For each of the 12 equally likely planned starts, take the lowest mean within two hours either way, keeping the outing inside the activity day. Average these 12 minima. |
| Relocation | Average `q` over all 15 hours to represent everyday exposure. |

Four consecutive hours at or below the rain threshold remove the day's travel rain cost under unrestricted timing. Those hours may still be hot or cold. Persistent rain costs more when few windows offer relief. A day of steady 2.5 mm/h rain at 20°C UTCI would cost 33⅓ points under all three schedules. There is no additional charge for a missed outing or a run of wet days.

### From hours to a ranking

At each weather grid point, let `H` be 100 minus 100/3 times the mean Dr. Li thermal penalty over the selected period. Let `R` be the mean daily rain cost for the chosen schedule. Compute `O = clip(H − (100/3) × R, 0, 100)` once per grid point and period. All hourly and daily penalties enter the averages in full. The period is the full 20 years or one calendar month pooled across those years.

For every inhabited 1 km cell, use the outdoor score of its weather grid point and the cell's own air score `A` and elevation factor `F` defined above. The travel score is `O × F`. The annual relocation score is `(0.8 × O + 0.2 × A) × F²`. Average the resulting scores using resident population weights. The air term uses 2020–2024 exposure throughout.

### Planning a three-day trip

For this separate statistic, a day must have **the same four consecutive hours** meeting both conditions. Each hour must have 13–26°C UTCI inclusive and at most 0.1 mm/h of regional liquid rain. Count how many days qualify in each real three-day stretch at a fixed weather grid point. The outing time can change from day to day. Report the population-weighted fraction of starts with at least two qualifying days. This preserves the tendency of wet or hot days to cluster. The result describes past weather and carries no points.

For example, June in Shanghai scores 85.57 for thermal comfort and 83.91 for travel before elevation. About 57.6% of historical June starts offered two qualifying days out of three. In Shenzhen the corresponding figures are 64.42, 62.36 and 0.8%. High UTCI can rule out an outing even when rain is easy to avoid. The trip statistic alone cannot identify the cause.

### Evidence and limits

Research on [human activity in Chinese cities](https://nhess.copernicus.org/articles/23/317/2023/nhess-23-317-2023.html) found that responses to rain intensity and duration varied by region. A [controlled running experiment at 5°C](https://pubmed.ncbi.nlm.nih.gov/31694361/) found greater cold strain in rain. Exploratory fits to hourly pedestrian counts in Melbourne, Seattle and Dublin gave the three curve parameters 0.60, 0.32 and 0.30 respectively. The formula weights each city equally. Foot traffic also reflects travel needs, shelter and local habits. The rain thresholds, cold multiplier, four-hour outing and scheduling assumptions express preferences for this ranking. Their numerical values have no universal physiological interpretation.

Regional hourly means can smooth a local downpour and spread a short shower across hours. The travel calculation assumes advance knowledge of the day's rain. Snow enters a separate trip comparison. [Low humidity, hot nights, thermal extremes and the most difficult three months](data/outdoor/comfort/README.md#other-diagnostics) help interpret the result without adding another penalty.
