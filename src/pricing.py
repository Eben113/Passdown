"""Transparent used-price rule for Passdown listings.

suggested = new_price × residual(condition) × age_factor × list_factor × demand_factor

The 'good' residual is calibrated in notebooks/05_pricing.ipynb from observed
Nigerian used vs new prices; the other condition steps are assumptions to be
re-estimated once the pilot collects matched listings (target: 150+ pairs).
"""

RESIDUAL = {"new": 0.85, "good": 0.65, "fair": 0.45, "poor": 0.25, "unknown": 0.55}
AGE_DECAY_PER_YEAR = 0.05      # edition ageing, floored at 0.6
OFF_LIST_FACTOR = 0.25         # book no longer on any local school list (swap/donate value only)
BAND = 0.15                    # ± range shown to sellers


def suggest_price(new_price, condition="good", years_old=0, on_current_list=True, demand_factor=1.0,
                  residual=None):
    """Return (low, suggested, high) in the same currency as new_price."""
    r = (residual or RESIDUAL).get(condition, RESIDUAL["unknown"])
    age = max(0.6, 1 - AGE_DECAY_PER_YEAR * max(0, years_old))
    lst = 1.0 if on_current_list else OFF_LIST_FACTOR
    p = new_price * r * age * lst * demand_factor
    return round(p * (1 - BAND), -1), round(p, -1), round(p * (1 + BAND), -1)
