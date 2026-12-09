# Olist Commercial & Operational Intelligence in Power BI

Open `Olist.pbip` in Power BI Desktop. Under **Transform data → Edit parameters**, set **DatasetPath** to the folder containing the extracted Olist CSV files, then select **Refresh**. The public project starts without an imported data cache. The query also reads individually gzip-compressed CSVs. The native visuals, Power Query expressions, DAX measures and relationships are editable in the PBIR and TMDL project files.

| Desktop page | Question | Screenshot |
| --- | --- | --- |
| Executive Overview | How do merchandise value and destination demand vary over time and geography? | [Executive](screenshots/01-executive.jpg) |
| Operational Intelligence | How often are deliveries late and how do reviewed orders compare? | [Operations](screenshots/02-operations.jpg) |
| Customer Intelligence | How many customers placed a second order during the observation window? | [Customer](screenshots/03-customer.jpg) |
| Commercial Performance | Which categories and seller states account for merchandise value? | [Commercial](screenshots/04-commercial.jpg) |
| Insights & Strategic Recommendations | Which service, retention and assortment questions merit investigation first? | [Decisions](screenshots/05-decisions.jpg) |

## Model and interpretation

The Power Query reader and table transformations are in [expressions.tmdl](Olist.SemanticModel/definition/expressions.tmdl). Follow the [relationships](Olist.SemanticModel/definition/relationships.tmdl) and [table definitions with DAX formulas](Olist.SemanticModel/definition/tables/) when tracing a filter. Keeping items, payments and reviews at separate grains prevents multiplying item value across payment installments or repeated reviews. Merchandise GMV sums item prices in BRL. Delivered AOV divides delivered item value by delivered orders. Review comparisons give each reviewed order equal weight. Late share uses comparable delivery and estimate timestamps, including the estimate time of day.

The report uses the registered [OlistNight theme](Olist.Report/StaticResources/RegisteredResources/OlistNight.json). Native tabs navigate the report. Each analytical page has a slicer for its subject. The narrative labelled **Full sample** is a historical observation that stays fixed when filtered. Page five prioritizes investigation and gives monitoring KPIs. Freight charged differs from fulfillment cost, the observed repeat rate depends on follow-up, and the delivery/review comparison cannot identify the effect of a delay on an individual buyer.

## Desktop validation

The local dataset refreshed and all five pages rendered. Desktop displayed R$13.59M merchandise GMV, R$137.04 delivered AOV, 8.1% late share, 2,997 repeat customers and 3,095 active sellers. Selecting One order showed zero repeat customers and 0.0% repeat share. Selecting Repeat changed the repeat-share card from 3.1% to 100% and clearing it restored the baseline. The screenshots show the unfiltered pages. A PBIX copy was saved locally with its imported model. Synchronized slicers, drill-through, custom report-page tooltips, bookmarks, reset buttons and DAX-driven formatting are outside the verified interaction set.

See [verified findings](../../docs/FINDINGS.md), [method and limitations](../../docs/METHOD.md), [data inventory](../../docs/DATA_DICTIONARY.md) and [source license](../../DATA_LICENSE.md).
