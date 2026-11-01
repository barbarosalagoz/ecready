"""Rule-based mapping of bank transactions to Electoral Commission categories."""

import re
from decimal import Decimal

EC_CATEGORIES: dict[str, str] = {
    # Money in
    "donation": "Donation",
    "membership_fee": "Membership fee",
    "other_income": "Other income",
    # Campaign expenditure categories (PPERA 2000, Schedule 8)
    "party_political_broadcasts": "Party political broadcasts",
    "advertising": "Advertising",
    "unsolicited_material": "Unsolicited material to electors",
    "manifesto": "Manifesto or referendum material",
    "market_research_canvassing": "Market research or canvassing",
    "media": "Press conferences and media",
    "transport": "Transport",
    "rallies_events": "Rallies and other events",
    # Not campaign expenditure
    "overheads": "Overheads and administration",
    "transfer": "Internal transfer",
}

INCOME_CATEGORIES = {"donation", "membership_fee", "other_income"}
CAMPAIGN_CATEGORIES = {
    "party_political_broadcasts",
    "advertising",
    "unsolicited_material",
    "manifesto",
    "market_research_canvassing",
    "media",
    "transport",
    "rallies_events",
}


def _rx(*patterns: str) -> re.Pattern:
    return re.compile("|".join(rf"\b{p}\b" for p in patterns), re.IGNORECASE)


# Checked in order; first match wins. Direction: "in", "out" or "any".
RULES: list[tuple[str, str, re.Pattern]] = [
    ("transfer", "any", _rx(r"tfr", r"transfer (?:to|from)", r"own account", r"savings")),
    ("membership_fee", "in", _rx(r"membership", r"subs", r"member fee")),
    ("other_income", "in", _rx(r"interest", r"refund", r"cashback")),
    ("manifesto", "out", _rx(r"manifesto")),
    ("party_political_broadcasts", "out", _rx(r"ppb", r"broadcast", r"video production")),
    ("advertising", "out", _rx(r"facebook", r"meta platforms", r"fb ads", r"google ads", r"adwords",
                               r"billboard", r"advert\w*")),
    ("unsolicited_material", "out", _rx(r"royal mail", r"leaflets?", r"print\w*", r"mailing", r"postage",
                                        r"freepost")),
    ("market_research_canvassing", "out", _rx(r"yougov", r"survey\w*", r"canvass\w*", r"phone bank",
                                              r"polling", r"focus group")),
    ("media", "out", _rx(r"press release", r"media", r"pr agency", r"photograph\w*")),
    ("transport", "out", _rx(r"trainline", r"lner", r"national rail", r"uber", r"taxi", r"fuel", r"petrol",
                             r"parking", r"car hire", r"coach hire")),
    ("rallies_events", "out", _rx(r"venue", r"hall hire", r"room hire", r"catering", r"pa hire",
                                  r"eventbrite", r"marquee")),
    ("overheads", "out", _rx(r"rent", r"business rates", r"electricity", r"energy", r"broadband", r"bt group",
                             r"insurance", r"accountan\w*", r"bank charges?", r"account fee", r"microsoft",
                             r"google workspace", r"zoom", r"stationery", r"payroll", r"salary", r"hmrc")),
]


def categorise(description: str | None, counterparty: str | None, amount: Decimal) -> str | None:
    """Return an EC category key, or None if a human needs to decide."""
    text = " ".join(filter(None, [description, counterparty]))
    direction = "in" if amount > 0 else "out"
    for category, rule_direction, pattern in RULES:
        if rule_direction in (direction, "any") and pattern.search(text):
            return category
    # Unexplained money in is treated as a donation: over-checking permissibility is
    # cheaper than missing a reportable donation. The treasurer can override it.
    if direction == "in":
        return "donation"
    return None
