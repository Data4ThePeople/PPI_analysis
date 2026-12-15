# Datasets

One section per dataset, updated whenever we learn something new.

## PPI commodity and final demand indexes (BLS flat files)

**What it is.** Monthly Producer Price Index levels, not seasonally adjusted.
`WPUFD4` is final demand, the headline. `WPU<code>` is each commodity in the
final demand weight file. `WPUFD41`, `WPUFD42` and `WPUFD43` (final demand
goods, services, construction) are used only for orphan items (see Filling).

**Where it comes from.** `https://download.bls.gov/pub/time.series/wp/`, every
`wp.data.*` file plus `wp.series` and `wp.item`, tab-separated. It needs a
browser-like User-Agent with a contact address. No key or request limit.
`scripts/fetch.py` downloads; `scripts/indexes.py` reads every file into
`data/processed/indexes.json`. The same series appears in more than one file;
a repeated month must carry the same value or the build stops.

**Version and vintage.** Pulled December 15, 2026, after the November 2026
release. BLS revises PPI indexes for four months after first release; August to
November 2026 carry the "P" (preliminary) footnote and will change. This pull
revised July to October 2026 (final demand's October 12-month change went
from 6.52% to 6.30%; September from 6.29% to 6.35%). November 2026 is 5.71%.
We pin the December 15 pull. A refresh is
`fetch.py --force`.

**Coverage and precision.** Index levels were published to one decimal
before July 2021 and to three decimals from July 2021 on (BLS notice, "Producer
Price Index to Publish Interim Index Values to 3 Decimal Places", December
2021). BLS did not revise the earlier history. With an index near 110, one
decimal moves a 12-month change by up to about 0.09 points from rounding
alone. This is what sets where the page starts (see Tie-out).

**Items without a published index.** BLS weights some commodities in final
demand but does not publish their index, usually because too few companies
report to publish without revealing one of them. Others stopped being
published partway through (military aircraft after May 2024, processed eggs
after January 2022). In November 2026, items with no index for the months a
term needs carried 1.53% of final demand weight (the filled share); from July
2022 on it ranges from 1.04% to 2.20%. Before 2021 it was 6% to 9%, mostly machinery and
equipment wholesaling (about 4% of weight, no published index 2014-2018).

**Recoded items.** BLS moved group 04 (hides, skins, leather) to 159F in the
index database while the weight files kept the 04 codes through December 2024.
Hides and the three footwear items are matched to their 159F series by name
(`chain.SERIES_ALIAS`). Finished leather, luggage and other leather goods have
no index under either code. Eleven more codes with no series of their own (nine
items and two parent groups) match exactly one series at the same code length
with the same name (BLS recoded the item and carried its history), for example
small arms 151301 to 151401. These are found automatically in `indexes.py` and
printed when it runs.

Separately, the page shows an item as one row when its code left the weight
tree in one December and a code with the same name entered it the next (21
pairs across the window, including the four leather items and the alias pairs
above). None of the old codes has an index of its own, so no price history is
mixed. The row's base weight is the old code's, because the base month is in
the old tree; the weight can differ a lot from the new code's (for example
159A09 rolled to January 2025 is 0.067; its successor 159A11 is 0.009 in
December 2025, after BLS's weight update). Some new codes have an index that
starts too late for the first term (027B01, 094A01, 101712, 131108, 336101,
371205), so they are estimated for part of the year; the page says so.

**Missing data.** None for FD4 in the window. October 2025 was published
(unlike the CPI): FD4 and all 4,341 commodity series with 2025 data have an
October 2025 value, so October 2026 has a full 12-month change. FD4 has a
November 2025 value, so November 2026 does too.

**License.** U.S. government work, public domain.

## Relative importance of commodities in final demand (BLS)

**What it is.** Each commodity's share of PPI final demand, in percent, as of
December. Commodity codes nest: a code's parent is the longest other code in
the same December that starts it (011101 Citrus fruits under 0111 under 011
under 01 Farm products under FD4). The six-digit codes are the leaves BLS
assigns weights to; higher levels are sums.

**Where it comes from.**
`https://www.bls.gov/ppi/tables/final-demand-relative-importance-of-commodities-{year}.xlsx`,
2014 to 2026, saved as `data/raw/weights/fd-commodities-{year}.xlsx`. The 2026
file is the same as `https://www.bls.gov/web/ppi/ppi-fdallrel.xlsx`. The
yearly files go back to 2014 (December 2012 and 2013); 2010-2013 URLs redirect.

**Version and vintage.** File Y holds December Y-2 and December Y-1, posted
each June. The December Y-1 column "reflects all sample revisions effective
January Y", so it is the weight set used for January to December of year Y.
We use that column (file Y+1, second column, for December Y). The same December
reprinted as the first column of the next file matches except for a few items:
see Known quirks.

**Weight updates inside the window.** January 2018 (2012 census shipments),
January 2021 (allocation to final demand from the 2012 BEA input-output
tables), January 2023 (2017 census shipments), January 2026 (allocation from
the 2017 input-output tables). Each is a January reset, which the chained
method handles.

**Changes over time.** Items enter and leave final demand from one December
to the next (848 leaves in December 2013, 783 in December 2025). Each term of
the chained formula is computed on its own December's tree. An item that left
and one that entered with the same name (the leather recode) are shown as one.

**Suppressed values.** BLS prints 0.000 for some items that had weight the
year before, and the table then falls short of 100: December 2019 (99.78),
December 2021 (99.80), December 2024 (99.96). The missing weight is farm
tractors, locomotives, nonpropelled ships and a few small items. When a
December falls short by more than 0.03, those items get their weight from the
December a year earlier (as used for that year, the second column of the
following file), rolled forward a year with BLS's formula and are filled like any item without
an index. Checked against what BLS printed for the same December a year
later: tractors 0.1195 (BLS later 0.116), locomotives 0.0730 (0.073), ships
0.0216 (0.023). December 2021 was never reprinted with values. `TIEOUT.md`
lists every restored item.

**Units and rounding.** Percent, three decimals; 0.000 means under 0.0005.
Leaves sum to 100 within about 0.02 apart from the short Decembers above.

**Known quirks.** Nonferrous metal ores (1021) prints 0.033 in December 2024
while its children sum to 0.043. Leaf weights are used, so this does not
matter.

**License.** U.S. government work, public domain.

## Method

**Chained contribution** (`scripts/chain.py`), the same structure as the CPI
balloon. For target month T, base B a year earlier, DP the December two years
before T's year and DN the December of the year before T's year (so for
T = December 2025, DN is December 2024, not December 2025):

    c = w_B x (I_DN/I_B - 1) + (FD_DN/FD_B) x RI_DN x (I_T/I_DN - 1)

w_B = RI_DP x (I_B/I_DP) / (FD_B/FD_DP), BLS's roll-forward. When T is a
December, B is DN and the first term is zero. An item that is only in the DN
tree (new in January) has only the second term; its base weight on the page
and in the filled share is K x RI_DN, its second-term weight. An item only in
the DP tree has only the first term. The terms add to the published 12-month
change exactly if the items and weights are complete.

**Filling items without an index: borrowed change, not residual.** A leaf
with no index for the months a term needs takes its nearest published
parent's own price change, at its own weight. This departs from the CPI
method, where a filled item takes the parent's residual (parent total minus
its published children). The residual works in the CPI because a CPI parent
index is built from its children with the same weights the headline uses. A
PPI parent index is not: it is weighted by all shipments of those products,
while final demand includes only the share sold to final buyers, and that
share differs item by item. So the residual of a PPI parent is not the
missing items' share of final demand. It produced changes such as -195% for
processed eggs in December 2025. We chose the borrowed change for that reason,
not for the size of the gap. (Its gaps are also smaller: in the months shown,
mean 0.013 points against 0.029 with the residual.) `FILL = "residual"` in
`chain.py` switches back.

Leaves with no published index anywhere above them (finished leather,
luggage, other leather goods; computer training schools through 2019) take
the change of final demand goods, services or construction, chosen by the
first two digits of the code (80 is construction; 01-15 goods; the rest
services). Using final demand's own
residual would force every month to tie out and hide the error.

**The price change shown (the color).** For an item with an index at both B
and T, it is that index's own 12-month change. This includes seasonal items
such as melons, which BLS publishes in June but not December: the contribution
must borrow (the chain needs December), but the color is the item's own change.
For an item without its own index for those months, it is the changes the item
was given in each term, linked: (1 + term-1 change) x (1 + term-2 change) - 1.
That is the parent's 12-month change when one parent is used throughout. The
page marks these with a dashed ring and calls them estimated. It is never
contribution divided by weight: the weight resets at DN, so that ratio is not a
price change (it gave +252% for other metal ores in March 2026, whose parent
rose 79.9%). An item that entered or left final demand at DN shows its change
since or through December, and the tooltip says so.

**The filled share.** The sum of base weights (as above) of every item that is
estimated in either term, including items estimated for only part of the
year, as a percent of final demand. Rule 3 of the tie-out and the large-miss
note use it.

**What the gap is.** Items with no published index (1-2% of weight) are
estimated, and the published indexes are rounded. Their combined error is the
gap between what the items add up to and the published change. We do not
force it away. The page shows it as a gray piece, so the pieces add up to the
published change, and states its size every month. In 2026 the gap runs
positive every month (+0.012 to +0.040); we have not identified a cause.

## Tie-out (`scripts/monthly.py`, `scripts/tieout.py`, `TIEOUT.md`)

Every month from December 2016 to November 2026 (120 months) is shown. The
tool is educational, so months that miss our tie-out stay in and are flagged
on the page with the reason (Eric, October 17, 2026).

The strict tie-out, fixed before looking at results. A month passes when:
1. both index values in its 12-month change were published to three decimals
   (base month July 2021 or later);
2. the items add up to the published change within 0.05 points, half of the
   0.1 precision BLS publishes 12-month changes at;
3. filled items carry 10% of weight or less (the filled share, defined under
   Method).

**Result.** 53 months pass, July 2022 to November 2026: mean absolute gap
0.012 points, largest 0.040 (May 2026), 44 within 0.02. 67 months are flagged,
December 2016 to June 2022, all for rule 1 (a one-decimal base month); 32 of
them also miss by more than 0.05, up to 0.26 points (October 2019). In 50 of
the 120 months the items round to a different one-decimal figure than BLS
publishes; the page shows both.

**Why the strict tie-out starts at July 2022.** Earlier months compare against
a one-decimal index, which BLS never revised to three decimals. Rounding alone
can move a 12-month change by up to about 0.09 points. The months from July
2021 to June 2022 land within 0.05, but their base month is one-decimal, so a
close match there can be luck. The window starts at December 2016, ten
years before the latest month.

**What the page shows for each month.** BLS's index values (one or three
decimals, as published), the 12-month change they give, what the items add
up to, the gray piece needed to reach BLS's figure, both rounded to one
decimal, and whether the month passes.

**Large misses.** For each month the build computes the largest change in the
12-month rate that rounding of BLS's two headline index values can cause:
half of the last published digit on each (0.05 before July 2021, 0.0005
after), carried through T/B. When a flagged month's gap is bigger than that,
the flag says so and gives the share of weight estimated from parent
categories. This happens in 20 months (December 2016 to January 2021, largest
October 2019: 0.257 against a bound of 0.086, with 6.1% of weight
estimated). The bound covers only the headline index; the item indexes were
also rounded to one decimal in those years, which adds to the gap on the
items side, so we attribute the excess to estimated items and item rounding
together, not to either alone. The date axis shades the one-decimal
months and marks every flagged month with a dot.

## What some PPI items measure (for the takeaways posts)

**Trade services are margins.** The wholesale and retail items (codes 57x and
58x, 33 items in September 2026) do not price the goods sold. BLS treats
stores and wholesalers as sellers of a service and prices the margin: selling
price minus the acquisition price of the same good. A margin can fall when the
price of the good rises, if the store's cost rises faster. Because the margin
is a dollar difference, it also rises when cost and price both rise at the same
percentage markup (cost $6 to $8 at a 50% markup moves the margin from $3 to
$4), so a rising margin index does not by itself show higher profit; the
margin also has to cover the seller's own costs. Sources: BLS,
"Wholesale and retail Producer Price Indexes: margin prices," Beyond the
Numbers, vol. 1 (https://www.bls.gov/opub/btn/volume-1/wholesale-and-retail-producer-price-indexes-margin-prices.htm);
BLS 2026 notice on final demand commodity weight allocations, which describes
trade services as "measured as the difference between selling and acquisition
price." BLS leaves zero or negative margins out of the calculation (BLS working
paper EC200070, 2020).

**Portfolio management follows asset values.** BLS prices it mostly from
management fees charged as a share of assets under management (fee = basis
points times fund value). The assets are held fixed at the start of the
period, with no inflows or outflows, and updated by the portfolio's rate of
return. So the index moves with market returns as well as fee rates. Source:
BLS factsheet, "Producer Price Index for Portfolio Management and Investment
Advice - NAICS 523940" (https://www.bls.gov/ppi/factsheets/producer-price-index-for-portfolio-management-and-investment-advice-naics-523940.htm).

**Airline passenger services** is what airlines receive for passenger
flights, a producer price, not the consumer fare in the CPI.

**Preliminary months.** BLS's "P" footnote covers the latest four months. The
September 2026 post used the October 17 pull (June to September preliminary);
the October 2026 post uses the November 13 pull (July to October preliminary),
which revised June to September. The November 2026 post and the diver use the
December 15 pull (August to November preliminary), which revised July to
October. That revision moved long-distance trucking's October 12-month change
from 28.8% to 26.2%, below May 2022 (26.9%), so the October post's "highest on
record" no longer holds in the December 15 pull.

**Charts and tie-out.** `scripts/takeaways.py` draws the five charts into
`charts/2026-09/` (the numbers behind each in `charts/2026-09/numbers/`);
`scripts/takeaways_tieout.py` recomputes every 12-month change from the raw
flat files and every contribution and total, and writes `TAKEAWAYS_TIEOUT.md`.
For October 2026, `scripts/october.py` draws `charts/2026-10/` (01 headline,
02 drivers, 03 trucking, 04 software, 05 fuels, 06 data centers, 07 printed circuit assemblies
back to June 1983) and `scripts/october_tieout.py`
writes `TAKEAWAYS_TIEOUT_2026-10.md`, recomputing every 12-month change from
the raw flat files, re-summing every contribution, and listing the words on
each chart with their support.
For November 2026, `scripts/november.py` draws `charts/2026-11/` in the site's
new chart design (01 headline, 02 drivers, 03 gasoline, 04 trucking, 05
margins, 06 machinery and vehicle wholesaling), each with a CSV of every number
drawn and a `.meta.json` with its title, caption, source and alt text.
`scripts/november_tieout.py` recomputes every number in those CSVs and each
stated rank and "since" claim from the raw flat files and
`monthly_items.csv`, and writes `TAKEAWAYS_TIEOUT_2026-11.md`.

**November charts, what each draws.** The drivers chart shows the 6 largest
changes each way (not 10) and nets the other 811 items. The gasoline chart is
the one-month change in unleaded regular gasoline (WPU057104), not seasonally
adjusted, drawn from December 2016; "largest one-month drop since April 2020"
is checked against the series' full flat-file history (from June 1977). The
margins chart shows, among the trade services items (codes 57x and 58x, 33
items), the 6 whose contribution to the 12-month change rose most from
October to November, with each item's 12-month change in both months; the
trade total is the sum of all 33 items' contributions. The machinery chart is
the index level of machinery and vehicle wholesaling (WPU571103), a margin
index, from its flat-file start in May 2019; "lowest since" compares index levels. The margins history chart
(05b) draws, for every month the diver covers (December 2016 to November
2026), the sum of the 33 trade items' contributions to the 12-month change, in
percentage points, as bars, with the published 12-month change of WPUFD4 as a
line on the same axis.

**Drivers, month to month (`scripts/drivers.py`).** For each item, its
contribution to the 12-month change in the latest month minus its contribution
in the month before, both from the same pull (so the month before is as
revised). The change mixes the new month's price move with the base month
moving forward a year. The chart draws the 10 largest each way and nets the
rest in one bar. Our items' change (+0.228 points, September to October 2026)
differs from the published rate's (+0.234) by the change in the tie-out gap.
The unweighted movers list keeps only items with their own published index.

**Fuels** are BLS commodity group 05, fuels and related products and power
(codes starting 05): gasoline, diesel, jet fuel and other refined products,
crude oil, natural gas, natural gas liquids and electric power. The fuels share
is fuels' contribution over our item total, not over BLS's published rate.

**System software publishing (WPU341101)** starts May 2022 (index 100.000), so
its 12-month change starts May 2023; before then the diver estimates it from
its parent category. It is not seasonally adjusted. Its December 2025 relative
importance is 0.919% (the weight BLS publishes); the diver's contribution uses
the October 2025 base weight rolled forward from December 2024 (1.086%), so
the post quotes BLS's published December 2025 weights for item sizes.

**Data center items** are our grouping, not a BLS category: nine published
commodity indexes for items used to build and run data centers. Computer
hardware: printed circuit assemblies, loaded boards, modules and consumer
external modems (WPU117861), computer storage devices (WPU115201), bare printed
circuit boards (WPU117849), electronic computers (WPU115101), integrated circuit
packages including microprocessors (WPU117839). Power equipment: nonferrous
wire and cable (WPU102603), switchgear and switchboard apparatus (WPU117522),
power and distribution transformers (WPU117409). Services: hosting, ASP and
other IT infrastructure provisioning (WPU381101). Each has its own published
index (none estimated from a parent), and each is also sold to buyers other
than data centers, so the group does not measure data center costs. Electric
power is left out: final demand has only residential and commercial power, not
the industrial rates many large data centers pay. 12-month changes come from
each index's full flat-file history (WPU117861 starts June 1982, so its
12-month changes start June 1983); weights are BLS's December 2025 relative
importance; contributions are the diver's.

**Machinery wholesaling outlook (chart 07, November 2026 post).** A
what-if, not a forecast. `november.machinery_outlook` holds the machinery and
vehicle wholesaling index (WPU571103) at its November 2026 level (127.74) for
December 2026 to November 2027 and runs the diver's chained-contribution
formula (Method, above) forward; it also runs the index 10% lower and 10%
higher. It first reproduces the diver's actual contributions for September to
November 2026 and stops if they differ. With the index held flat, the second
term is zero for 2027 months, so the result does not depend on the unknown
December 2026 weights or on final demand's future path. Weights are BLS's
December 2024 (3.133) and December 2025 (3.493) relative importance. BLS
publishes no list of the products inside this index; its sibling index for
parts and supplies (WPU571102) is separate.

**Long-distance trucking (WPU301202)** starts June 2009 in the flat files, so
its 12-month change starts June 2010. The takeaways chart uses that full
history, not only the diver's window. Trucking prices often carry fuel
surcharges; BLS, "The Impact of Fuel Surcharges on the PPI" (Current Price
Topics, second quarter 2011), describes transportation PPIs falling as
surcharges fell in 2009. BLS does not split surcharges from base rates in
this index.

## EIA weekly refinery utilization (November 2026 post, gasoline section)

**What it is.** U.S. Energy Information Administration series PET.WPULEUS3.W:
percent utilization of operable refining capacity, United States, weekly
(weeks ending Friday), from the Weekly Petroleum Status Report. Pulled through
the EIA API v2 by `scripts/refinery.py` (key from the shared d4tp `.env`) and
cached in `data/raw/eia/WPULEUS3.json`.

**Version and vintage.** Pulled December 15, 2026; the last week is the week
ending December 4, 2026 (report of December 9). The next report, December 16,
adds the week ending December 11. EIA revises weekly estimates when monthly
data come in, so older weeks can change.

**Coverage.** Starts the week ending November 2, 1990. The chart folds weeks
into ISO weeks of the year (week 53 counted as week 52). The gray band is the
lowest and highest reading for each week in 2021-2025; the dotted line is the
highest for each week from November 1990 through 2025. "Highest for that week since 1990"
compares a 2026 week with every earlier reading for the same ISO week,
1990 included.

**Known quirks.** The February 2021 low (56.0%, week ending February 26) is
the Texas freeze, when cold weather shut down several Gulf Coast refineries
(EIA, Today in Energy, https://www.eia.gov/todayinenergy/detail.php?id=46936).
EIA's monthly figure for November 2026 (96%, in the December 2026 Short-Term
Energy Outlook) is a monthly average, not a weekly reading.

## CPI gasoline (November 2026 post, margins text only)

**What it is.** BLS Consumer Price Index, U.S. city average, not seasonally
adjusted: CUUR0000SETB01 (gasoline, all types) and CUUR0000SS47014 (regular
unleaded gasoline). Pulled through the BLS public API v1 by
`scripts/fetch_context.py` and saved as fetched in
`data/raw/cu/cpi_gasoline.json`. Used only to compare the one-month change in
pump prices with the one-month change in the PPI for regular gasoline
(WPU057104). The CPI price includes taxes and the retailer's margin; the PPI
price is what refiners receive, so the gap between the two changes is not
the margin itself.

**Version and vintage.** Pulled December 15, 2026; November 2026 is the latest
month.

## EIA weekly distillate stocks (November 2026 post, diesel text only)

**What it is.** EIA series WDISTUS1: U.S. ending stocks of distillate fuel oil
(which includes diesel), thousand barrels, weekly (weeks ending Friday), from
the Weekly Petroleum Status Report. Pulled through the EIA API v2 by
`scripts/fetch_context.py` and saved in `data/raw/eia/WDISTUS1.json`, from
January 2025. Pulled December 15, 2026; the last week ends December 4, 2026.

## Item breadth (exploration, November 2026)

**The question.** How unusual was each month's price change at the item level,
judged against each item's own history, and how does September 2026 compare
with 2021-2022? `scripts/item_breadth.py` computes it from
`data/processed/indexes.json` (the charts in `charts/2026-09-breadth/` were
built from the October 17, 2026 pull; rerunning now uses the December 15 pull
and writes `charts/2026-11-breadth/`) and
`scripts/item_breadth_charts.py` draws `charts/2026-09-breadth/`.

**Items.** Each month, the six-digit leaves in that year's weight tree. An item
is judged only if it has its own index for the month and at least 60 months of
history in the baseline. Items with no index are left out, not filled: a
borrowed parent change says nothing about the item's own history. Items judged
carry 90.6% to 98.2% of final demand weight in the 12-month view (lowest in
2014-2015), and shares are of the weight judged. The number judged moves (688 in
September 2026, 708 in January 2026, in the 12-month view) as BLS stops or starts
publishing series. The 60 months count the whole baseline, including months
after the one judged. The leather items use the 8-digit 159F series
(`chain.SERIES_ALIAS`) through the December 2024 tree and the 6-digit series that
carry their own codes after that, so these tiny items change series in 2025.

**Weights.** In all three views, each month T uses the December relative
importance for T's year (restored items included, as under Suppressed values),
rolled forward to the month before T with BLS's formula: RI x (I_T-1/I_DN) /
(FD_T-1/FD_DN). The 12-month view uses this same recent weight, not the weight a
year earlier, so its shares describe today's basket. An item with no index at DN
or T-1 is treated as flat since December: RI / (FD_T-1/FD_DN). Weight-file codes with no series of
their own use the recoded series listed under Recoded items.

**The three tests.** Percent change, sample standard deviation. Change greater than the item's average plus 1 standard
deviation; plus 2; and top 10% of the item's months, meaning at most 10% of the
baseline months were equal to or above this one. Counting ties against the
month keeps a run of zero changes from reaching the top 10%.

**Three views.** (1) Monthly: not seasonally adjusted one-month change, average
and SD over February 2012 to September 2026. (2) Monthly adjusted for time of
year: the same, after subtracting the item's own average for that calendar
month. This matters because many items reprice in January and October, and
September tends to be quiet: on view 1 January averages 19.6% of items over
1 SD and September 7.8%. (3) 12-month change, average and SD over January 2013
to September 2026; overlapping months make this series smooth, and one price jump stays in it
for 12 readings, so it measures how long increases last as well as how many
items had them.

**Limits.** The baseline includes every month shown, including 2021-2022 and
September 2026. The check files `monthly_pre2020.csv` and `yoy_pre2020.csv` use
a baseline ending December 2019, and `monthly_from2021.csv` one starting July
2021, when BLS moved to three decimals. These change the levels a lot. In the 12-month view,
September 2026 goes from 22.2% to 50.2% of items over 1 SD and from 6.4% to 32.6%
over 2 SD, because the full baseline lets 2021-2022 widen each item's SD. Its
rank moves much less (28 to 26, and 29 to 27, of 153). January 2022 stays the
highest monthly reading by count and by weight in all of them.
June to September 2026 are preliminary. Each calendar month's average in view 2
rests on about 15 readings and includes the month being judged.

## Federal funds target rate (12-month breadth chart only)

**What it is.** `DFEDTARU`, the upper limit of the Federal Reserve's federal
funds target range, daily, from FRED (`scripts/fetch_fedfunds.py`, pulled
November 1, 2026; last value in the chart September 30, 2026). A change is dated
the day it took effect, usually the day after the Fed's decision: FRED shows
March 17, 2022 for the first increase of that cycle. The chart
(`scripts/item_breadth_fed.py`) shows it on its own panel under the breadth
lines, on the same time axis, with no second y-scale. It shows timing only and
does not test whether one moved the other. **License.** Federal Reserve data via
FRED, public.

## S&P 500 month-end closes (takeaway 5 chart only)

**What it is.** The S&P 500 index (S&P Dow Jones Indices), the close on the
last trading day of each month, January 2015 on. Price index, not total return.
**Where it comes from.** `scripts/fetch_sp500.py`: daily closes from Yahoo
Finance (^GSPC), because FRED's SP500 series reaches back only ten years
(October 20, 2016). Every full month in FRED's window is checked against FRED;
the 120 month-end closes match within 0.0002. Writes
`data/raw/sp500_month_end.json`.
**The one-month shift.** The chart plots, at month T, the S&P 500's 12-month
change to the end of month T-1, since BLS holds a portfolio's assets fixed from
the start of the period and updates them by the rate of return. Over October
2016 to September 2026, the correlation between portfolio management's 12-month
change and the S&P 500's is 0.81 with no shift, 0.90 with one month, 0.83 with
two and 0.70 with three; one month is the closest match. A monthly-average
close gives the same answer (0.90 at one month).
**License.** S&P Dow Jones Indices data; used here for a chart with credit.

## CPI airline fares (alternate jet fuel chart only)

`CUUR0000SETG01`, CPI-U airline fares, U.S. city average, not seasonally
adjusted, from the BLS API (`scripts/fetch_cpi.py`), 2015 on. Matches the
CPI_analysis project's earlier pull in every month. No October 2025 value:
BLS published no CPI that month, so the chart has a gap.

## Airline fuel cost shares (takeaway 4 text only)

Cited, not computed. BTS, "US Airlines Gained $16 Million in Second Quarter
2026" (Form 41 data filed as of August 28, 2026): fuel was $11.7 billion, 21.7%
of domestic operating expenses (15.0% in 2Q 2025), and $5.8 billion, 31.1% of
international operating expenses (20.9%). bts.gov blocks scripted downloads;
figures read from the release text as indexed and from the AJOT reprint.
IATA press release No. 26, June 7, 2026: fuel 31.4% of total airline operating
expenses in 2026 (forecast), 25.4% in 2025; North American airlines "have
largely moved away from fuel hedging"; "airlines are still absorbing part of
the hike in their bottom lines."
