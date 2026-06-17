"""
build_dataset.py — hand-curated gold dataset for the Auditron 10-K extraction eval.

Each example is a real excerpt of MD&A prose / reconstructed financial table from a
2025 (or FY2026 for Walmart) Form 10-K, with HAND-VERIFIED (metric, value, period)
reference triples. Unlike auto-extraction from fragmented inline-XBRL, every value
here was read directly from data/raw/*.txt and checked by hand.

Difficulty reflects extraction difficulty:
  easy   — a few clearly-stated triples, unambiguous periods
  medium — ~8-12 triples, a full small table or mixed prose/table
  hard   — dense multi-row, multi-period tables with footnotes, negatives,
           and GAAP vs. non-GAAP distinctions

Distribution: 8 easy / 8 medium / 4 hard, 4 per company across 5 industries.
Run:  uv run python build_dataset.py
"""

import json
from pathlib import Path

OUT = Path(__file__).parent / "data" / "dataset.jsonl"


def t(metric, value, period):
    return {"metric": metric, "value": value, "period": period}


EXAMPLES = []


def add(company, industry, source, difficulty, excerpt, reference, note):
    EXAMPLES.append(
        {
            "company": company,
            "industry": industry,
            "source": source,
            "difficulty": difficulty,
            "excerpt": excerpt.strip(),
            "reference": reference,
            "_note": note,
        }
    )


# ─────────────────────────────────────────────────────────────────────────────
# APPLE (tech) — FY2025 Form 10-K, Item 7  (fiscal year ended late Sept 2025)
# ─────────────────────────────────────────────────────────────────────────────
APPLE_SRC = "Apple Inc., 2025 Form 10-K, Item 7 (MD&A)"

add(
    "Apple Inc.", "tech", APPLE_SRC, "easy",
    """
Provision for Income Taxes

Provision for income taxes, effective tax rate and statutory federal income tax rate for 2025, 2024 and 2023 were as follows (dollars in millions):

    Provision for income taxes        2025: $20,719    2024: $29,749    2023: $16,741

The Company's effective tax rate for 2025 was lower than the statutory federal income tax rate primarily due to a lower effective tax rate on foreign earnings, including the impact of changes in unrecognized tax benefits, the impact of the U.S. federal R&D credit, and tax benefits from share-based compensation, partially offset by a change in valuation allowance and state income taxes. The provision for income taxes represents the Company's estimate of taxes owed on its earnings across all jurisdictions in which it operates, and is a key input to the Company's reported net income.
""",
    [
        t("Provision for income taxes", "$20,719 million", "FY2025"),
        t("Provision for income taxes", "$29,749 million", "FY2024"),
        t("Provision for income taxes", "$16,741 million", "FY2023"),
    ],
    "Apple FY2025 10-K, Provision for Income Taxes table; provision row only (subset of table), values hand-verified.",
)

add(
    "Apple Inc.", "tech", APPLE_SRC, "easy",
    """
Gross Margin

Products and Services gross margin and gross margin percentage for 2025, 2024 and 2023 were as follows (dollars in millions):

    Total gross margin        2025: $195,201    2024: $180,683    2023: $169,148

Products Gross Margin
Products gross margin increased during 2025 compared to 2024 primarily due to favorable costs and a different mix of products, partially offset by tariff costs.

Services Gross Margin
Services gross margin increased during 2025 compared to 2024 primarily due to higher Services net sales and a different mix of services. The Company's future gross margins can be impacted by a variety of factors, as discussed in Part I, Item 1A of this Form 10-K under the heading "Risk Factors." As a result, the Company believes, in general, gross margins will be subject to volatility and downward pressure.
""",
    [
        t("Total gross margin", "$195,201 million", "FY2025"),
        t("Total gross margin", "$180,683 million", "FY2024"),
        t("Total gross margin", "$169,148 million", "FY2023"),
    ],
    "Apple FY2025 10-K, Gross Margin table; total gross margin row only (subset), values hand-verified.",
)

add(
    "Apple Inc.", "tech", APPLE_SRC, "medium",
    """
Operating Expenses

Operating expenses for 2025, 2024 and 2023 were as follows (dollars in millions):

    Research and development               2025: $34,550    2024: $31,370    2023: $29,915
    Selling, general and administrative    2025: $27,601    2024: $26,097    2023: $24,932
    Total operating expenses               2025: $62,151    2024: $57,467    2023: $54,847

Research and Development
The growth in R&D expense during 2025 compared to 2024 was primarily driven by increases in headcount-related expenses and infrastructure-related costs.

Selling, General and Administrative
The growth in selling, general and administrative expense during 2025 compared to 2024 was primarily driven by increases in headcount-related expenses and variable selling expenses.
""",
    [
        t("Research and development", "$34,550 million", "FY2025"),
        t("Research and development", "$31,370 million", "FY2024"),
        t("Research and development", "$29,915 million", "FY2023"),
        t("Selling, general and administrative", "$27,601 million", "FY2025"),
        t("Selling, general and administrative", "$26,097 million", "FY2024"),
        t("Selling, general and administrative", "$24,932 million", "FY2023"),
        t("Total operating expenses", "$62,151 million", "FY2025"),
        t("Total operating expenses", "$57,467 million", "FY2024"),
        t("Total operating expenses", "$54,847 million", "FY2023"),
    ],
    "Apple FY2025 10-K, Operating Expenses table (3 rows x 3 years); dollar rows only, values hand-verified.",
)

add(
    "Apple Inc.", "tech", APPLE_SRC, "hard",
    """
Segment Operating Performance

The following table shows net sales by reportable segment for 2025, 2024 and 2023 (dollars in millions):

    Americas               2025: $178,353    2024: $167,045    2023: $162,560
    Europe                 2025: $111,032    2024: $101,328    2023: $94,294
    Greater China          2025: $64,377     2024: $66,952     2023: $72,559
    Japan                  2025: $28,703     2024: $25,052     2023: $24,257
    Rest of Asia Pacific   2025: $33,696     2024: $30,658     2023: $29,615
    Total net sales        2025: $416,161    2024: $391,035    2023: $383,285

Americas net sales increased during 2025 compared to 2024 primarily due to higher net sales of iPhone and Services. Europe net sales increased primarily due to higher net sales of Services, iPhone and Mac. Greater China net sales decreased primarily due to lower net sales of iPhone, partially offset by higher net sales of Mac. Japan net sales increased primarily due to higher net sales of iPhone, Services and iPad. Rest of Asia Pacific net sales increased primarily due to higher net sales of iPhone, Services and Mac.
""",
    [
        t("Americas net sales", "$178,353 million", "FY2025"),
        t("Americas net sales", "$167,045 million", "FY2024"),
        t("Americas net sales", "$162,560 million", "FY2023"),
        t("Europe net sales", "$111,032 million", "FY2025"),
        t("Europe net sales", "$101,328 million", "FY2024"),
        t("Europe net sales", "$94,294 million", "FY2023"),
        t("Greater China net sales", "$64,377 million", "FY2025"),
        t("Greater China net sales", "$66,952 million", "FY2024"),
        t("Greater China net sales", "$72,559 million", "FY2023"),
        t("Japan net sales", "$28,703 million", "FY2025"),
        t("Japan net sales", "$25,052 million", "FY2024"),
        t("Japan net sales", "$24,257 million", "FY2023"),
        t("Rest of Asia Pacific net sales", "$33,696 million", "FY2025"),
        t("Rest of Asia Pacific net sales", "$30,658 million", "FY2024"),
        t("Rest of Asia Pacific net sales", "$29,615 million", "FY2023"),
        t("Total net sales", "$416,161 million", "FY2025"),
        t("Total net sales", "$391,035 million", "FY2024"),
        t("Total net sales", "$383,285 million", "FY2023"),
    ],
    "Apple FY2025 10-K, Segment Operating Performance table (6 rows x 3 years = 18 triples), values hand-verified.",
)


# ─────────────────────────────────────────────────────────────────────────────
# WALMART (retail) — FY2026 Form 10-K (fiscal year ended Jan 31, 2026)
# ─────────────────────────────────────────────────────────────────────────────
WMT_SRC = "Walmart Inc., FY2026 Form 10-K filed 2026-03-13, Item 7 (MD&A)"

add(
    "Walmart Inc.", "retail", WMT_SRC, "easy",
    """
Margin

Our objective of prioritizing margin focuses on growth with a focus on incremental margin accretion through a combination of productivity improvements as well as category and business mix. The following reflects results for the fiscal years ended January 31 (amounts in millions):

    Net sales           2026: $706,413    2025: $674,538
    Operating income    2026: $29,825     2025: $29,348

We invest in technology and process improvements to increase productivity, manage inventory and reduce costs, and we operate with discipline by managing expenses and optimizing the efficiency of how we work. Our objective is to achieve operating income leverage, which we define as growing operating income at a faster rate than net sales.
""",
    [
        t("Net sales", "$706,413 million", "FY2026"),
        t("Net sales", "$674,538 million", "FY2025"),
        t("Operating income", "$29,825 million", "FY2026"),
        t("Operating income", "$29,348 million", "FY2025"),
    ],
    "Walmart FY2026 10-K, Margin section; net sales & operating income (dollars), values hand-verified.",
)

add(
    "Walmart Inc.", "retail", WMT_SRC, "easy",
    """
Growth

Calendar comparable sales, including the impact of fuel, for the fiscal years ended January 31, 2026 and 2025 were as follows (with fuel):

    Walmart U.S.       2026: 4.3%    2025: 4.8%
    Sam's Club U.S.    2026: 2.9%    2025: 4.7%

Walmart U.S. comparable sales increased 4.3% and 4.8% in fiscal 2026 and 2025, respectively. Comparable sales in fiscal 2026 were driven by growth in average ticket and transactions, and also reflected growth in unit volumes and strength in all merchandise categories. Sam's Club U.S. comparable sales increased 2.9% and 4.7% in fiscal 2026 and 2025, respectively, reflecting strong sales in grocery, health and wellness and general merchandise.
""",
    [
        t("Walmart U.S. comparable sales (with fuel)", "4.3%", "FY2026"),
        t("Walmart U.S. comparable sales (with fuel)", "4.8%", "FY2025"),
        t("Sam's Club U.S. comparable sales (with fuel)", "2.9%", "FY2026"),
        t("Sam's Club U.S. comparable sales (with fuel)", "4.7%", "FY2025"),
    ],
    "Walmart FY2026 10-K, Growth section; calendar comparable sales with fuel, values hand-verified.",
)

add(
    "Walmart Inc.", "retail", WMT_SRC, "medium",
    """
Margin

The following company performance metrics are presented for the fiscal years ended January 31 (amounts in millions):

    Net sales                                       2026: $706,413    2025: $674,538
    Percentage change from comparable period        2026: 4.7%        2025: 5.0%
    Gross profit as a percentage of net sales       2026: 24.2%       2025: 24.1%
    Operating expenses as a percentage of net sales 2026: 20.9%       2025: 20.7%
    Operating income as a percentage of net sales   2026: 4.2%        2025: 4.4%

Gross profit as a percentage of net sales increased 8 and 40 basis points for fiscal 2026 and 2025, respectively. Operating expenses as a percentage of net sales increased 20 and 36 basis points for fiscal 2026 and 2025, respectively, primarily due to higher self-insured general liability claims expense in the U.S. and a charge related to modification of certain share-based compensation arrangements for our PhonePe subsidiary.
""",
    [
        t("Net sales", "$706,413 million", "FY2026"),
        t("Net sales", "$674,538 million", "FY2025"),
        t("Net sales percentage change from comparable period", "4.7%", "FY2026"),
        t("Net sales percentage change from comparable period", "5.0%", "FY2025"),
        t("Gross profit as a percentage of net sales", "24.2%", "FY2026"),
        t("Gross profit as a percentage of net sales", "24.1%", "FY2025"),
        t("Operating expenses as a percentage of net sales", "20.9%", "FY2026"),
        t("Operating expenses as a percentage of net sales", "20.7%", "FY2025"),
        t("Operating income as a percentage of net sales", "4.2%", "FY2026"),
        t("Operating income as a percentage of net sales", "4.4%", "FY2025"),
    ],
    "Walmart FY2026 10-K, Company Performance Metrics table (mix of $ and %), values hand-verified.",
)

add(
    "Walmart Inc.", "retail", WMT_SRC, "medium",
    """
Growth

For the fiscal years ended January 31, 2026 and 2025, comparable sales and the impact of fuel were as follows. The fuel impact (the effect of fuel sales on comparable sales) was:

    Walmart U.S. fuel impact       2026: 0.0%      2025: (0.1)%
    Sam's Club U.S. fuel impact    2026: (1.9)%    2025: (1.5)%

Walmart U.S. eCommerce sales positively contributed approximately 4.3% and 2.9% to comparable sales for fiscal 2026 and 2025, respectively. This growth reflects continued strength in customer and Walmart+ member engagement with omnichannel offerings, and was primarily driven by store-fulfilled pickup and delivery. Sam's Club U.S. eCommerce sales positively contributed approximately 3.3% and 2.3% to comparable sales for fiscal 2026 and 2025, respectively, which reflects continued strength in member engagement with omnichannel offerings.
""",
    [
        t("Walmart U.S. fuel impact on comparable sales", "0.0%", "FY2026"),
        t("Walmart U.S. fuel impact on comparable sales", "(0.1)%", "FY2025"),
        t("Sam's Club U.S. fuel impact on comparable sales", "(1.9)%", "FY2026"),
        t("Sam's Club U.S. fuel impact on comparable sales", "(1.5)%", "FY2025"),
        t("Walmart U.S. eCommerce contribution to comparable sales", "approximately 4.3%", "FY2026"),
        t("Walmart U.S. eCommerce contribution to comparable sales", "approximately 2.9%", "FY2025"),
        t("Sam's Club U.S. eCommerce contribution to comparable sales", "approximately 3.3%", "FY2026"),
        t("Sam's Club U.S. eCommerce contribution to comparable sales", "approximately 2.3%", "FY2025"),
    ],
    "Walmart FY2026 10-K, Growth section; fuel impact + eCommerce contribution, values hand-verified.",
)


# ─────────────────────────────────────────────────────────────────────────────
# JOHNSON & JOHNSON (healthcare) — FY2025 Form 10-K, Item 7
# ─────────────────────────────────────────────────────────────────────────────
JNJ_SRC = "Johnson & Johnson, FY2025 Form 10-K filed 2026-02-11, Item 7 (MD&A)"

add(
    "Johnson & Johnson", "healthcare", JNJ_SRC, "easy",
    """
Innovative Medicine segment

Innovative Medicine segment sales in 2025 were $60.4 billion, an increase of 6.0% from 2024, which included operational growth of 5.3% and a positive currency impact of 0.7%. U.S. sales were $36.3 billion, an increase of 7.0%. International sales were $24.1 billion, an increase of 4.6%, which included operational growth of 2.9% and a positive currency impact of 1.7%. In 2025, the net impact of acquisitions and divestitures on the worldwide Innovative Medicine segment operational sales growth was a positive 1.2%, related to CAPLYTA. In 2025, the negative impact of the STELARA sales decline, primarily due to biosimilar competition, was an approximate 10.4%, 12.3% and 7.9% on worldwide, U.S. and international Innovative Medicine segment operational sales, respectively.
""",
    [
        t("Innovative Medicine segment sales (worldwide)", "$60.4 billion", "FY2025"),
        t("Innovative Medicine segment sales (U.S.)", "$36.3 billion", "FY2025"),
        t("Innovative Medicine segment sales (international)", "$24.1 billion", "FY2025"),
    ],
    "JNJ FY2025 10-K, Innovative Medicine segment prose; worldwide/U.S./international sales, values hand-verified.",
)

add(
    "Johnson & Johnson", "healthcare", JNJ_SRC, "easy",
    """
MedTech segment

The MedTech segment sales in 2025 were $33.8 billion, an increase of 6.1% from 2024, which included operational growth of 5.4% and a positive currency impact of 0.7%. U.S. sales were $17.4 billion, an increase of 6.6% as compared to the prior year. International sales were $16.4 billion, an increase of 5.5% as compared to the prior year, which included operational growth of 4.1% and a positive currency impact of 1.4%. In 2025, the net impact of acquisitions and divestitures on the MedTech segment worldwide operational sales growth was a positive 1.1% primarily related to the Shockwave acquisition.
""",
    [
        t("MedTech segment sales (worldwide)", "$33.8 billion", "FY2025"),
        t("MedTech segment sales (U.S.)", "$17.4 billion", "FY2025"),
        t("MedTech segment sales (international)", "$16.4 billion", "FY2025"),
    ],
    "JNJ FY2025 10-K, MedTech segment prose; worldwide/U.S./international sales, values hand-verified.",
)

add(
    "Johnson & Johnson", "healthcare", JNJ_SRC, "medium",
    """
Research and Development expense

Research and development expense by segment of business was as follows (dollars in millions):

    Innovative Medicine                  2025: $11,827 (19.6% of sales)    2024: $13,529 (23.8% of sales)
    MedTech                              2025: $2,838 (8.4% of sales)      2024: $3,703 (11.6% of sales)
    Total research and development       2025: $14,665 (15.6% of sales)   2024: $17,232 (19.4% of sales)

Research and development decreased as a percent to sales primarily driven by acquired in-process research & development expense of $1.25 billion to secure the global rights to the NM26 bispecific antibody (Yellow Jersey acquisition) in the Innovative Medicine business in 2024, and leverage resulting from investment prioritization in the Innovative Medicine business.
""",
    [
        t("Innovative Medicine research and development expense", "$11,827 million", "FY2025"),
        t("Innovative Medicine research and development expense", "$13,529 million", "FY2024"),
        t("MedTech research and development expense", "$2,838 million", "FY2025"),
        t("MedTech research and development expense", "$3,703 million", "FY2024"),
        t("Total research and development expense", "$14,665 million", "FY2025"),
        t("Total research and development expense", "$17,232 million", "FY2024"),
        t("Innovative Medicine R&D as % of segment sales", "19.6%", "FY2025"),
        t("Innovative Medicine R&D as % of segment sales", "23.8%", "FY2024"),
        t("MedTech R&D as % of segment sales", "8.4%", "FY2025"),
        t("MedTech R&D as % of segment sales", "11.6%", "FY2024"),
        t("Total R&D as % of sales", "15.6%", "FY2025"),
        t("Total R&D as % of sales", "19.4%", "FY2024"),
    ],
    "JNJ FY2025 10-K, R&D expense by segment table ($ + % of sales), values hand-verified.",
)

add(
    "Johnson & Johnson", "healthcare", JNJ_SRC, "hard",
    """
Income before tax by segment

Income before tax by segment of business was as follows (dollars in millions):

    Innovative Medicine          income before tax  2025: $22,266   2024: $18,919   (36.9% / 33.2% of segment sales)
    MedTech                      income before tax  2025: $4,113    2024: $3,740    (12.2% / 11.7% of segment sales)
    Segment earnings before tax                     2025: $26,379   2024: $22,659   (28.0% / 25.5% of segment sales)
    (Income) Expenses not allocated to segments     2025: $(6,202)  2024: $5,972
    Worldwide income before tax                     2025: $32,581   2024: $16,687   (34.6% / 18.8% of total sales)

Amounts not allocated to segments include interest (income) expense and general corporate (income) expense. The fiscal year 2025 includes the reversal of approximately $7.0 billion of the previously accrued talc reserve. The fiscal year 2024 includes charges for talc matters of approximately $5.1 billion and a loss of approximately $0.4 billion related to the debt to equity exchange of the Company's remaining shares of Kenvue Common Stock.
""",
    [
        t("Innovative Medicine income before tax", "$22,266 million", "FY2025"),
        t("Innovative Medicine income before tax", "$18,919 million", "FY2024"),
        t("MedTech income before tax", "$4,113 million", "FY2025"),
        t("MedTech income before tax", "$3,740 million", "FY2024"),
        t("Segment earnings before tax", "$26,379 million", "FY2025"),
        t("Segment earnings before tax", "$22,659 million", "FY2024"),
        t("(Income) expenses not allocated to segments", "$(6,202) million", "FY2025"),
        t("(Income) expenses not allocated to segments", "$5,972 million", "FY2024"),
        t("Worldwide income before tax", "$32,581 million", "FY2025"),
        t("Worldwide income before tax", "$16,687 million", "FY2024"),
        t("Innovative Medicine income before tax as % of segment sales", "36.9%", "FY2025"),
        t("Innovative Medicine income before tax as % of segment sales", "33.2%", "FY2024"),
        t("MedTech income before tax as % of segment sales", "12.2%", "FY2025"),
        t("MedTech income before tax as % of segment sales", "11.7%", "FY2024"),
        t("Segment earnings before tax as % of segment sales", "28.0%", "FY2025"),
        t("Segment earnings before tax as % of segment sales", "25.5%", "FY2024"),
        t("Worldwide income before tax as % of total sales", "34.6%", "FY2025"),
        t("Worldwide income before tax as % of total sales", "18.8%", "FY2024"),
    ],
    "JNJ FY2025 10-K, Income before tax by segment table (with negative + % rows), values hand-verified.",
)


# ─────────────────────────────────────────────────────────────────────────────
# EXXON MOBIL (energy) — FY2025 Form 10-K, Item 7
# ─────────────────────────────────────────────────────────────────────────────
XOM_SRC = "Exxon Mobil Corp., FY2025 Form 10-K filed 2026-02-18, Item 7 (MD&A)"

add(
    "Exxon Mobil Corp.", "energy", XOM_SRC, "easy",
    """
Recent Business Environment

The Corporation closely monitors market trends and works to mitigate both operating and capital cost impacts in all price environments. Strategic changes implemented over the past several years enabled the Corporation to capture $15.1 billion of structural cost savings versus 2019, including $3 billion of savings during 2025, through increased operational efficiencies, workforce reductions, divestment-related reductions, and other cost-saving measures.

Transportation of Kazakhstan Production
The Corporation holds a 25 percent interest in Tengizchevroil, LLP (TCO) and a 16.8 percent working interest in the Kashagan field in Kazakhstan. For reference, after-tax earnings related to the Corporation's interests in Kazakhstan in 2025 were approximately $1.1 billion, and its share of combined oil and gas production was approximately 320 thousand oil-equivalent barrels per day.
""",
    [
        t("Cumulative structural cost savings versus 2019", "$15.1 billion", "FY2025 (cumulative)"),
        t("Structural cost savings", "$3 billion", "FY2025"),
        t("After-tax earnings related to Kazakhstan interests", "approximately $1.1 billion", "FY2025"),
    ],
    "Exxon FY2025 10-K, Recent Business Environment + Kazakhstan prose; $20B/2030 target excluded as forward-looking goal.",
)

add(
    "Exxon Mobil Corp.", "energy", XOM_SRC, "medium",
    """
Upstream Financial Results

Upstream earnings (loss) on a U.S. GAAP basis were as follows (millions of dollars):

    United States    2025: 5,063     2024: 6,426     2023: 4,202
    Non-U.S.         2025: 16,291    2024: 18,964    2023: 17,106
    Total            2025: 21,354    2024: 25,390    2023: 21,308

In 2025, Upstream production averaged 4.7 million oil-equivalent barrels per day, our highest production in over 40 years, with Permian reaching 1.6 million net oil-equivalent barrels per day and Guyana achieving record annual production. Lower realizations, driven primarily by lower crude prices, decreased earnings versus the prior year, partially offset by advantaged volume growth in Permian and Guyana.
""",
    [
        t("Upstream earnings — United States (U.S. GAAP)", "$5,063 million", "FY2025"),
        t("Upstream earnings — United States (U.S. GAAP)", "$6,426 million", "FY2024"),
        t("Upstream earnings — United States (U.S. GAAP)", "$4,202 million", "FY2023"),
        t("Upstream earnings — Non-U.S. (U.S. GAAP)", "$16,291 million", "FY2025"),
        t("Upstream earnings — Non-U.S. (U.S. GAAP)", "$18,964 million", "FY2024"),
        t("Upstream earnings — Non-U.S. (U.S. GAAP)", "$17,106 million", "FY2023"),
        t("Upstream earnings — Total (U.S. GAAP)", "$21,354 million", "FY2025"),
        t("Upstream earnings — Total (U.S. GAAP)", "$25,390 million", "FY2024"),
        t("Upstream earnings — Total (U.S. GAAP)", "$21,308 million", "FY2023"),
    ],
    "Exxon FY2025 10-K, Upstream Financial Results; U.S. GAAP earnings rows (3x3), values hand-verified.",
)

add(
    "Exxon Mobil Corp.", "energy", XOM_SRC, "medium",
    """
Upstream Operational Results

Net production of crude oil, natural gas liquids, bitumen and synthetic oil, net natural gas production available for sale, and oil-equivalent production were as follows:

    Worldwide net liquids production (thousands of barrels daily)        2025: 3,329    2024: 2,987    2023: 2,449
    Worldwide net natural gas production (millions of cubic feet daily)  2025: 8,442    2024: 8,078    2023: 7,734
    Oil-equivalent production (thousands of oil-equivalent barrels daily)2025: 4,736    2024: 4,333    2023: 3,738

Natural gas is converted to an oil-equivalent basis at six million cubic feet per one thousand barrels. 2025 production of 4.7 million oil-equivalent barrels per day increased 403 thousand barrels per day from 2024. Permian reached 1.6 million net oil-equivalent barrels per day and Guyana production exceeded 700 thousand gross oil-equivalent barrels per day.
""",
    [
        t("Worldwide net liquids production", "3,329 thousand barrels daily", "FY2025"),
        t("Worldwide net liquids production", "2,987 thousand barrels daily", "FY2024"),
        t("Worldwide net liquids production", "2,449 thousand barrels daily", "FY2023"),
        t("Worldwide net natural gas production", "8,442 million cubic feet daily", "FY2025"),
        t("Worldwide net natural gas production", "8,078 million cubic feet daily", "FY2024"),
        t("Worldwide net natural gas production", "7,734 million cubic feet daily", "FY2023"),
        t("Oil-equivalent production", "4,736 thousand oil-equivalent barrels daily", "FY2025"),
        t("Oil-equivalent production", "4,333 thousand oil-equivalent barrels daily", "FY2024"),
        t("Oil-equivalent production", "3,738 thousand oil-equivalent barrels daily", "FY2023"),
    ],
    "Exxon FY2025 10-K, Upstream Operational Results; non-dollar production metrics with units, values hand-verified.",
)

add(
    "Exxon Mobil Corp.", "energy", XOM_SRC, "hard",
    """
Energy Products Financial Results (millions of dollars)

    Earnings (loss) (U.S. GAAP)
        United States    2025: 2,992    2024: 2,099    2023: 6,123
        Non-U.S.         2025: 4,431    2024: 1,934    2023: 6,019
        Total            2025: 7,423    2024: 4,033    2023: 12,142
    Identified Items
        United States    2025: (118)    2024: (34)     2023: 192
        Non-U.S.         2025: 601      2024: 113      2023: (48)
        Total            2025: 483      2024: 79       2023: 144
    Earnings (loss) excluding Identified Items (Non-GAAP)
        United States    2025: 3,110    2024: 2,133    2023: 5,931
        Non-U.S.         2025: 3,830    2024: 1,821    2023: 6,067
        Total            2025: 6,940    2024: 3,954    2023: 11,998

In 2025, refining margins increased from the prior year on record demand, but remained within the 10-year historical range (2010-2019). Identified items in 2025 reflected a $0.5 billion gain mainly driven by asset sales.
""",
    [
        t("Energy Products earnings (U.S. GAAP) — United States", "$2,992 million", "FY2025"),
        t("Energy Products earnings (U.S. GAAP) — United States", "$2,099 million", "FY2024"),
        t("Energy Products earnings (U.S. GAAP) — United States", "$6,123 million", "FY2023"),
        t("Energy Products earnings (U.S. GAAP) — Non-U.S.", "$4,431 million", "FY2025"),
        t("Energy Products earnings (U.S. GAAP) — Non-U.S.", "$1,934 million", "FY2024"),
        t("Energy Products earnings (U.S. GAAP) — Non-U.S.", "$6,019 million", "FY2023"),
        t("Energy Products earnings (U.S. GAAP) — Total", "$7,423 million", "FY2025"),
        t("Energy Products earnings (U.S. GAAP) — Total", "$4,033 million", "FY2024"),
        t("Energy Products earnings (U.S. GAAP) — Total", "$12,142 million", "FY2023"),
        t("Energy Products Identified Items — United States", "$(118) million", "FY2025"),
        t("Energy Products Identified Items — United States", "$(34) million", "FY2024"),
        t("Energy Products Identified Items — United States", "$192 million", "FY2023"),
        t("Energy Products Identified Items — Non-U.S.", "$601 million", "FY2025"),
        t("Energy Products Identified Items — Non-U.S.", "$113 million", "FY2024"),
        t("Energy Products Identified Items — Non-U.S.", "$(48) million", "FY2023"),
        t("Energy Products Identified Items — Total", "$483 million", "FY2025"),
        t("Energy Products Identified Items — Total", "$79 million", "FY2024"),
        t("Energy Products Identified Items — Total", "$144 million", "FY2023"),
        t("Energy Products earnings excluding Identified Items (Non-GAAP) — United States", "$3,110 million", "FY2025"),
        t("Energy Products earnings excluding Identified Items (Non-GAAP) — United States", "$2,133 million", "FY2024"),
        t("Energy Products earnings excluding Identified Items (Non-GAAP) — United States", "$5,931 million", "FY2023"),
        t("Energy Products earnings excluding Identified Items (Non-GAAP) — Non-U.S.", "$3,830 million", "FY2025"),
        t("Energy Products earnings excluding Identified Items (Non-GAAP) — Non-U.S.", "$1,821 million", "FY2024"),
        t("Energy Products earnings excluding Identified Items (Non-GAAP) — Non-U.S.", "$6,067 million", "FY2023"),
        t("Energy Products earnings excluding Identified Items (Non-GAAP) — Total", "$6,940 million", "FY2025"),
        t("Energy Products earnings excluding Identified Items (Non-GAAP) — Total", "$3,954 million", "FY2024"),
        t("Energy Products earnings excluding Identified Items (Non-GAAP) — Total", "$11,998 million", "FY2023"),
    ],
    "Exxon FY2025 10-K, Energy Products Financial Results; GAAP / Identified Items / non-GAAP (3 blocks x 3 rows x 3 years, with negatives), values hand-verified.",
)


# ─────────────────────────────────────────────────────────────────────────────
# JPMORGAN CHASE (finance) — FY2025 Form 10-K, Item 7
# ─────────────────────────────────────────────────────────────────────────────
JPM_SRC = "JPMorgan Chase & Co., FY2025 Form 10-K filed 2026-02-13, Item 7 (MD&A)"

add(
    "JPMorgan Chase & Co.", "finance", JPM_SRC, "easy",
    """
Firmwide overview

JPMorganChase reported net income of $57.0 billion for 2025, down 2%, earnings per share of $20.02, ROE of 17% and ROTCE of 20%.

Total net revenue was $182.4 billion, up 3%. Net interest income ("NII") of $95.4 billion, up 3%, was driven by higher Markets net interest income, higher revolving balances in Card Services, higher wholesale deposit balances, and the impact of investment securities activity. Noninterest revenue ("NIR") was $87.0 billion, up 2%, reflecting higher Markets noninterest revenue, higher asset management fees in AWM and CCB, higher auto operating lease income, and higher Payments and investment banking fees.
""",
    [
        t("Net income", "$57.0 billion", "FY2025"),
        t("Total net revenue", "$182.4 billion", "FY2025"),
        t("Net interest income", "$95.4 billion", "FY2025"),
        t("Noninterest revenue", "$87.0 billion", "FY2025"),
    ],
    "JPMorgan FY2025 10-K, Firmwide overview prose; headline figures, values hand-verified.",
)

add(
    "JPMorgan Chase & Co.", "finance", JPM_SRC, "medium",
    """
Financial performance of JPMorganChase

Selected income statement data for the year ended December 31 (in millions, except per share data):

    Noninterest revenue          2025: $87,004     2024: $84,973
    Net interest income          2025: $95,443     2024: $92,583
    Total net revenue            2025: $182,447    2024: $177,556
    Total noninterest expense    2025: $95,640     2024: $91,797
    Net income                   2025: $57,048     2024: $58,471
    Diluted earnings per share   2025: $20.02      2024: $19.75

Net income decreased 2% compared with the prior year, while total net revenue increased 3%, reflecting growth in both net interest income and noninterest revenue, partially offset by higher noninterest expense and a higher provision for credit losses.
""",
    [
        t("Noninterest revenue", "$87,004 million", "FY2025"),
        t("Noninterest revenue", "$84,973 million", "FY2024"),
        t("Net interest income", "$95,443 million", "FY2025"),
        t("Net interest income", "$92,583 million", "FY2024"),
        t("Total net revenue", "$182,447 million", "FY2025"),
        t("Total net revenue", "$177,556 million", "FY2024"),
        t("Total noninterest expense", "$95,640 million", "FY2025"),
        t("Total noninterest expense", "$91,797 million", "FY2024"),
        t("Net income", "$57,048 million", "FY2025"),
        t("Net income", "$58,471 million", "FY2024"),
        t("Diluted earnings per share", "$20.02", "FY2025"),
        t("Diluted earnings per share", "$19.75", "FY2024"),
    ],
    "JPMorgan FY2025 10-K, Financial performance table (6 rows x 2 years), values hand-verified.",
)

add(
    "JPMorgan Chase & Co.", "finance", JPM_SRC, "medium",
    """
Provision for credit losses

The provision for credit losses for the year ended December 31 was as follows (in millions):

    Total consumer                   2025: $11,522    2024: $9,923    2023: $6,983
    Wholesale                        2025: $2,718     2024: $731      2023: $2,299
    Total provision for credit losses2025: $14,212    2024: $10,678   2023: $9,320

The provision for credit losses was $14.2 billion. Net charge-offs were $9.8 billion and the net addition to the allowance for credit losses was $4.4 billion. The consumer provision was driven by Card Services and included $2.2 billion related to the Apple Card transaction, while the wholesale provision was driven by net increases in the loan and lending-related commitment portfolios.
""",
    [
        t("Total consumer provision for credit losses", "$11,522 million", "FY2025"),
        t("Total consumer provision for credit losses", "$9,923 million", "FY2024"),
        t("Total consumer provision for credit losses", "$6,983 million", "FY2023"),
        t("Wholesale provision for credit losses", "$2,718 million", "FY2025"),
        t("Wholesale provision for credit losses", "$731 million", "FY2024"),
        t("Wholesale provision for credit losses", "$2,299 million", "FY2023"),
        t("Total provision for credit losses", "$14,212 million", "FY2025"),
        t("Total provision for credit losses", "$10,678 million", "FY2024"),
        t("Total provision for credit losses", "$9,320 million", "FY2023"),
    ],
    "JPMorgan FY2025 10-K, Provision for credit losses table (3 rows x 3 years), values hand-verified.",
)

add(
    "JPMorgan Chase & Co.", "finance", JPM_SRC, "hard",
    """
Revenue

Year ended December 31 (in millions):

    Investment banking fees            2025: $9,615      2024: $8,910      2023: $6,519
    Principal transactions             2025: $27,212     2024: $24,787     2023: $24,460
    Lending- and deposit-related fees  2025: $9,093      2024: $7,606      2023: $7,413
    Asset management fees              2025: $20,327     2024: $17,801     2023: $15,220
    Commissions and other fees         2025: $8,539      2024: $7,530      2023: $6,836
    Investment securities losses       2025: $(57)       2024: $(1,021)    2023: $(3,180)
    Mortgage fees and related income   2025: $1,381      2024: $1,401      2023: $1,176
    Card income                        2025: $4,720      2024: $5,497      2023: $4,784
    Other income                       2025: $6,174      2024: $12,462     2023: $5,609
    Noninterest revenue                2025: $87,004     2024: $84,973     2023: $68,837
    Net interest income                2025: $95,443     2024: $92,583     2023: $89,267
    Total net revenue                  2025: $182,447    2024: $177,556    2023: $158,104

Investment banking fees increased, reflecting higher debt underwriting, advisory and equity underwriting fees in CIB. Other income decreased, reflecting the absence of the $7.9 billion net gain related to Visa shares recorded in the second quarter of 2024.
""",
    [
        t("Investment banking fees", "$9,615 million", "FY2025"),
        t("Investment banking fees", "$8,910 million", "FY2024"),
        t("Investment banking fees", "$6,519 million", "FY2023"),
        t("Principal transactions", "$27,212 million", "FY2025"),
        t("Principal transactions", "$24,787 million", "FY2024"),
        t("Principal transactions", "$24,460 million", "FY2023"),
        t("Lending- and deposit-related fees", "$9,093 million", "FY2025"),
        t("Lending- and deposit-related fees", "$7,606 million", "FY2024"),
        t("Lending- and deposit-related fees", "$7,413 million", "FY2023"),
        t("Asset management fees", "$20,327 million", "FY2025"),
        t("Asset management fees", "$17,801 million", "FY2024"),
        t("Asset management fees", "$15,220 million", "FY2023"),
        t("Commissions and other fees", "$8,539 million", "FY2025"),
        t("Commissions and other fees", "$7,530 million", "FY2024"),
        t("Commissions and other fees", "$6,836 million", "FY2023"),
        t("Investment securities losses", "$(57) million", "FY2025"),
        t("Investment securities losses", "$(1,021) million", "FY2024"),
        t("Investment securities losses", "$(3,180) million", "FY2023"),
        t("Mortgage fees and related income", "$1,381 million", "FY2025"),
        t("Mortgage fees and related income", "$1,401 million", "FY2024"),
        t("Mortgage fees and related income", "$1,176 million", "FY2023"),
        t("Card income", "$4,720 million", "FY2025"),
        t("Card income", "$5,497 million", "FY2024"),
        t("Card income", "$4,784 million", "FY2023"),
        t("Other income", "$6,174 million", "FY2025"),
        t("Other income", "$12,462 million", "FY2024"),
        t("Other income", "$5,609 million", "FY2023"),
        t("Noninterest revenue", "$87,004 million", "FY2025"),
        t("Noninterest revenue", "$84,973 million", "FY2024"),
        t("Noninterest revenue", "$68,837 million", "FY2023"),
        t("Net interest income", "$95,443 million", "FY2025"),
        t("Net interest income", "$92,583 million", "FY2024"),
        t("Net interest income", "$89,267 million", "FY2023"),
        t("Total net revenue", "$182,447 million", "FY2025"),
        t("Total net revenue", "$177,556 million", "FY2024"),
        t("Total net revenue", "$158,104 million", "FY2023"),
    ],
    "JPMorgan FY2025 10-K, Revenue table (12 rows x 3 years = 36 triples, incl. negatives), values hand-verified.",
)


# ─────────────────────────────────────────────────────────────────────────────
# Context paragraphs — genuine MD&A narrative from each filing used to pad
# excerpts to the PRD's 200-word floor. Each paragraph was checked to contain
# NO (metric, value, period) triple, so padding never changes the gold labels.
# ─────────────────────────────────────────────────────────────────────────────
CONTEXT = {
    "Apple Inc.": [
        "The following discussion should be read in conjunction with the consolidated financial statements and accompanying notes included in Part II, Item 8 of this Form 10-K. This Item generally discusses 2025 and 2024 items and year-to-year comparisons between 2025 and 2024. Discussions of 2023 items and year-to-year comparisons between 2024 and 2023 can be found in Management's Discussion and Analysis in the Company's Annual Report on Form 10-K for the fiscal year ended September 28, 2024.",
        "Macroeconomic conditions, including inflation, interest rates and currency fluctuations, have directly and indirectly impacted, and could in the future materially impact, the Company's results of operations and financial condition. The Company's fiscal year is the 52- or 53-week period that ends on the last Saturday of September.",
        "Beginning in the second quarter of 2025, new U.S. tariffs were announced, including additional tariffs on imports from China, India, Japan, South Korea, Taiwan, Vietnam and the EU, among others. In response, several countries have imposed, or threatened to impose, reciprocal tariffs on imports from the U.S. and other retaliatory measures. Tariffs and other measures applied to the Company's products or their components can have a material adverse impact on the Company's business, results of operations and financial condition, including impacting the Company's supply chain, pricing and gross margin. The ultimate impact remains uncertain.",
    ],
    "Walmart Inc.": [
        "We expect continued uncertainty in our business and the global economy due to the following factors: tariffs and trade restrictions; inflationary trends; fluctuations in global currencies; swings in macroeconomic conditions and their effect on consumer confidence; changes in employment trends; volatility in fuel prices; and supply chain pressures, any of which may impact our results.",
        "We are committed to helping customers save money and live better through everyday low prices, supported by everyday low costs. At times, we adjust our business strategies to maintain and strengthen our competitive positions in the countries in which we operate. We define our financial priorities as Growth, Margin and Returns.",
        "Our net sales and gross profit margin are influenced in part by our pricing and merchandising strategies in response to cost increases. Those pricing strategies include absorbing cost increases instead of passing them on to our customers and members; reducing prices in certain merchandise categories; and focusing on opening price points for certain food categories. Merchandising strategies include working with our suppliers to reduce product costs, focusing on private label brands and smaller pack sizes, and securing ocean carrier and container capacity. These strategies have and may continue to impact gross profit as a percentage of net sales.",
    ],
    "Johnson & Johnson": [
        "The Company maintains a policy that no end customer will be permitted direct delivery of product to a location other than the billing location. The Company has been and will continue to offer 340B discounts to covered entities on all of its covered outpatient drugs. The 340B Drug Pricing Program is a U.S. federal government program requiring drug manufacturers to provide significant discounts on covered outpatient drugs to covered entities.",
        "Research and development activities represent a significant part of the Company's business. These expenditures relate to the processes of discovering, testing and developing new products, upfront payments and developmental milestones, improving existing products, as well as ensuring product efficacy and regulatory compliance prior to launch. The Company remains committed to investing in research and development with the aim of delivering high quality and innovative products.",
        "For discussion on results of operations and financial condition pertaining to the fiscal years 2024 and 2023, see the Company's Annual Report on Form 10-K for the fiscal year ended December 29, 2024, Item 7. Management's discussion and analysis of results of operations and financial condition. Note that values throughout this discussion may have been rounded.",
    ],
    "Exxon Mobil Corp.": [
        "ExxonMobil has a diverse growth portfolio of exploration and development opportunities, which allows the Corporation to be selective in its investments, maximizing shareholder value, and mitigating political and technical risks. The Upstream capital program is focused on low cost-of-supply opportunities, including continued growth in Guyana and the Permian Basin, as well as LNG expansion opportunities in Qatar, Mozambique, Papua New Guinea, and the United States.",
        "ExxonMobil believes prices over the long term will continue to be driven by market supply and demand, with the demand side largely being a function of general economic activities, levels of prosperity, technology advances, consumer preference, and government policies. On the supply side, prices may be significantly impacted by political events, the actions of OPEC or OPEC+ and other large government resource owners, alternative energy sources, and other factors.",
        "With the largest refining footprint among international oil companies, ExxonMobil's Energy Products earnings are closely tied to industry refining margins. Refining margins are a function of the difference between what a refinery pays for its raw materials and the market prices for the products produced. While industry refining margins significantly impact Energy Products earnings, strong operational performance, product mix optimization, and disciplined cost control are also critical to strong financial performance.",
    ],
    "JPMorgan Chase & Co.": [
        "This executive overview of the MD&A highlights selected information and does not contain all of the information that is important to readers of the Firm's 2025 Form 10-K. For a complete description of the trends and uncertainties, as well as the risks and critical accounting estimates affecting the Firm, the 2025 Form 10-K should be read in its entirety.",
        "This section provides a comparative discussion of JPMorganChase's Consolidated Results of Operations on a reported basis for the two-year period ended December 31, 2025, unless otherwise specified. Factors that relate primarily to a single business segment or Corporate are discussed in more detail in the results of that segment or Corporate.",
        "For management reporting purposes, the Firm has three reportable business segments — Consumer & Community Banking, Commercial & Investment Bank and Asset & Wealth Management — with the remaining activities in Corporate. Comparisons noted in the sections below are for the full year of 2025 versus the full year of 2024, unless otherwise specified.",
    ],
}

MIN_WORDS = 200


def word_count(s):
    return len(s.split())


def pad_excerpt(excerpt, company, seed):
    """Prepend genuine MD&A context (no triples) until the excerpt clears MIN_WORDS."""
    paras = CONTEXT.get(company, [])
    if not paras:
        return excerpt
    chosen = []
    wc = word_count(excerpt)
    i = 0
    while wc < MIN_WORDS and i < len(paras):
        para = paras[(seed + i) % len(paras)]
        if para not in chosen:
            chosen.append(para)
            wc += word_count(para)
        i += 1
    if not chosen:
        return excerpt
    return "\n\n".join(chosen) + "\n\n" + excerpt


# ─────────────────────────────────────────────────────────────────────────────
# Validation — the dataset is the eval's measurement instrument, so we refuse to
# write one that violates the PRD's invariants.
# ─────────────────────────────────────────────────────────────────────────────
import re
from collections import Counter

# PRD spec
TARGET_DIFFICULTY = {"easy": 8, "medium": 8, "hard": 4}
WORD_FLOOR, WORD_CEILING = 200, 800


def value_numbers(value):
    """Core numeric tokens from a value string that must appear in the excerpt."""
    return re.findall(r"\(?\d[\d,]*\.?\d*\)?", value)


def validate(records):
    """Return a list of human-readable problems (empty list == valid)."""
    problems = []

    # Distribution and per-company balance
    diff = Counter(r["difficulty"] for r in records)
    if dict(diff) != TARGET_DIFFICULTY:
        problems.append(f"difficulty {dict(diff)} != target {TARGET_DIFFICULTY}")
    for company, n in Counter(r["company"] for r in records).items():
        if n != 4:
            problems.append(f"{company}: {n} examples (expected 4)")

    seen_excerpts = {}
    for r in records:
        eid, exc, refs = r["id"], r["excerpt"], r["reference"]

        # Word count within PRD bounds
        wc = word_count(exc)
        if not (WORD_FLOOR <= wc <= WORD_CEILING):
            problems.append(f"{eid}: {wc} words outside [{WORD_FLOOR}, {WORD_CEILING}]")

        # Non-empty references
        if not refs:
            problems.append(f"{eid}: no reference triples")

        # No duplicate triples within an example
        keys = [(t["metric"], t["value"], t["period"]) for t in refs]
        for k, c in Counter(keys).items():
            if c > 1:
                problems.append(f"{eid}: duplicate triple {k} x{c}")

        # Faithfulness: every gold value must appear verbatim in the excerpt
        for t in refs:
            for num in value_numbers(t["value"]):
                if num not in exc and num.strip("()") not in exc:
                    problems.append(
                        f"{eid}: value {t['value']!r} ({t['metric']!r}) not found in excerpt"
                    )
                    break

        # Duplicate excerpts across examples
        if exc in seen_excerpts:
            problems.append(f"{eid}: excerpt duplicates {seen_excerpts[exc]}")
        else:
            seen_excerpts[exc] = eid

    return problems


def build_records():
    """Assemble the final dataset records (padding each excerpt exactly once)."""
    records = []
    per_company_idx = {}
    for i, ex in enumerate(EXAMPLES, start=1):
        seed = per_company_idx.get(ex["company"], 0)
        per_company_idx[ex["company"]] = seed + 1
        excerpt = pad_excerpt(ex["excerpt"], ex["company"], seed)
        records.append({
            "id": f"ex{i:03d}",
            "company": ex["company"],
            "industry": ex["industry"],
            "source": ex["source"],
            "difficulty": ex["difficulty"],
            "excerpt": excerpt,
            "reference": ex["reference"],
            "notes": f"{word_count(excerpt)} words; {len(ex['reference'])} reference triples. {ex['_note']}",
        })
    return records


def main():
    records = build_records()

    problems = validate(records)
    if problems:
        print(f"VALIDATION FAILED ({len(problems)} problems) — dataset NOT written:")
        for p in problems:
            print(f"  - {p}")
        raise SystemExit(1)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in records) + "\n",
        encoding="utf-8",
    )

    # summary (derived from the records we actually wrote)
    wcs = [word_count(r["excerpt"]) for r in records]
    print(f"Wrote {len(records)} examples to {OUT}")
    print(f"Difficulty: {dict(Counter(r['difficulty'] for r in records))}")
    print(f"Per company: {dict(Counter(r['company'] for r in records))}")
    print(f"Word counts: min={min(wcs)}, max={max(wcs)}, mean={sum(wcs) // len(wcs)}")
    print(f"Total reference triples: {sum(len(r['reference']) for r in records)}")
    print("Validation: OK")


if __name__ == "__main__":
    main()
