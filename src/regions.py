"""World Bank regional classification (ISO3 -> region) and aggregate detection."""

_WB = {
    "East Asia & Pacific": "ASM AUS BRN CHN FJI FSM GUM HKG IDN JPN KHM KIR KOR LAO MAC MHL MMR MNG MNP MYS NCL NRU NZL PHL PLW PNG PRK PYF SGP SLB THA TLS TON TUV VNM VUT WSM TWN",
    "Europe & Central Asia": "ALB AND ARM AUT AZE BEL BGR BIH BLR CHE CHI CYP CZE DEU DNK ESP EST FIN FRA FRO GBR GEO GIB GRC GRL HRV HUN IMN IRL ISL ITA KAZ KGZ LIE LTU LUX LVA MCO MDA MKD MNE NLD NOR POL PRT ROU RUS SMR SRB SVK SVN SWE TJK TKM TUR UKR UZB XKX OWID_KOS",
    "Latin America & Caribbean": "ABW ARG ATG BHS BLZ BOL BRA BRB CHL COL CRI CUB CUW CYM DMA DOM ECU GRD GTM GUY HND HTI JAM KNA LCA MAF MEX NIC PAN PER PRI PRY SLV SUR SXM TCA TTO URY VCT VEN VGB VIR",
    "Middle East & North Africa": "ARE BHR DJI DZA EGY IRN IRQ ISR JOR KWT LBN LBY MAR MLT OMN PSE QAT SAU SYR TUN YEM ESH",
    "North America": "BMU CAN USA",
    "South Asia": "AFG BGD BTN IND LKA MDV NPL PAK",
    "Sub-Saharan Africa": "AGO BDI BEN BFA BWA CAF CIV CMR COD COG COM CPV ERI ETH GAB GHA GIN GMB GNB GNQ KEN LBR LSO MDG MLI MOZ MRT MUS MWI NAM NER NGA RWA SDN SEN SLE SOM SSD STP SWZ SYC TCD TGO TZA UGA ZAF ZMB ZWE REU MYT",
}
REGION_OF = {code: region for region, codes in _WB.items() for code in codes.split()}
REGIONS = list(_WB.keys())

# Short labels used in charts
SHORT = {
    "East Asia & Pacific": "East Asia & Pac.",
    "Europe & Central Asia": "Europe & C. Asia",
    "Latin America & Caribbean": "Latin Am. & Carib.",
    "Middle East & North Africa": "MENA",
    "North America": "North America",
    "South Asia": "South Asia",
    "Sub-Saharan Africa": "Sub-Saharan Africa",
}


def is_country(code) -> bool:
    """True for a real country/territory code, False for regional/income aggregates."""
    if not isinstance(code, str) or not code:
        return False
    if code == "OWID_KOS":
        return True
    return not code.startswith("OWID")


def region(code):
    return REGION_OF.get(code, "Unclassified")
