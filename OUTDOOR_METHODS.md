# Travel outdoors and relocation preferences

The travel ranking asks how often someone can plan a comfortable outing in the scored urban area. The annual relocation ranking describes an environmental preference for a person moving from lower elevation. Its three inputs are outdoor opportunities, fine-particle exposure and elevation. Housing, healthcare, employment and other aspects of relocation fall outside its scope. [Explore the rankings](https://lisiqi1983.github.io/global-city-thermal-comfort/outdoor.html) · [Data and rebuild instructions](data/outdoor/README.md)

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

In Custom, open **Compare rain, air and elevation** with the 13–26°C band selected. If the thermal controls use a different band, the page offers to switch and keep your dates. Only then does it load the environmental data for the selected five-year weather blocks. Turning off rain restores windows that meet the thermal condition alone. Turning on air adds its 20% weighting. Turning on elevation applies F for travel or F² when air is included. The sliders for the thermal ranking continue to operate on its own temperature histogram. [Data, field definitions and offline check](data/outdoor/README.md)

## Coverage in this release

The 689 urban areas contain 268,386 occupied 1 km cells, counting each cell within its own study footprint. All have five consecutive years of 0.01° SatPM estimates and an elevation factor within the calibrated range. Both annual rankings therefore cover 689 areas. Of the 8,268 city and calendar-month combinations, 8,267 meet the weather rule. Ahvaz (listed as Ahwaz), Iran, has 89.5% complete resident-days in July. Its July row reports this coverage and leaves the travel scores and rank blank.

Across the cities, the median absolute difference between resident-weighted PM₂.₅ at 0.01° and 0.1° is 0.89 µg/m³ for the same five years. The 95th percentile is 3.22 µg/m³. The annual CSV includes relocation estimates under the coarser resolution and a longer historical exposure average for comparison. The source terrain spans −376 to 4,266 m after the single coastal correction documented in the [source notes](SOURCES.md#outdoor-travel-and-relocation-inputs).

The sensitivity to rain can be much larger. Cali, Colombia moves from 505th when outings must stay dry to 93rd when light rain throughout an outing is acceptable, using the same 07:00–22:00 clock in both comparisons. The default passing-shower setting is intermediate. The travel table lets readers compare all three using the city and dates that interest them. [Annual scores for every scenario](data/outdoor/annual.csv) · [Upstream file URLs and SHA-256 checksums](data/outdoor/source_manifest.csv)

Clock choice also matters. Under the passing-shower rule, Malang, Indonesia ranks 48th for 07:00–22:00 outings and 642nd when all outing hours must fall in daylight. A visitor planning evening activities can use the former, while the latter is more relevant to a daytime visit. A leading score for a coastal city such as Lima describes comfortable outing windows. Even the daylight setting can count overcast hours; a preference for clear skies would require a separate measure.
