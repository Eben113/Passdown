"""Impact model shared by notebook 06 and the app's simulator."""

PARAMS = {  # (low, central, high)
    "books_per_student": (6, 8, 12), "reuse_rate": (0.40, 0.60, 0.75), "displacement": (0.60, 0.80, 0.90),
    "used_ratio": (0.55, 0.65, 0.75), "fee": (0.05, 0.05, 0.05), "swap_share": (0.15, 0.25, 0.35),
    "book_kg": (0.25, 0.40, 0.60), "co2_per_kg": (2.4, 2.4, 2.4),
}
CENTRAL = {k: v[1] for k, v in PARAMS.items()}
CO2_SOURCE = ("Pihkola et al. (2010), VTT Research Notes 2560: ~1.2 kg CO2e for a 300-page, 500 g book, "
              "raw materials to retailer warehouse (2.4 kg CO2e per kg).")


def impact(students, price, adoption, p=None):
    """Annual impact for one market. price is per new book (any currency; savings returned in the same)."""
    p = {**CENTRAL, **(p or {})}
    users = students * adoption
    reused = users * p["books_per_student"] * p["reuse_rate"]
    avoided = reused * p["displacement"]
    sold = reused * (1 - p["swap_share"])
    revenue = sold * price * p["used_ratio"] * p["fee"]
    return {
        "pupils_reached": users, "books_reused": reused, "new_books_avoided": avoided,
        "household_savings": avoided * price - revenue, "paper_t": avoided * p["book_kg"] / 1000,
        "co2_t": avoided * p["book_kg"] * p["co2_per_kg"] / 1000, "swaps": reused * p["swap_share"],
        "platform_revenue": revenue, "student_years_funded": avoided / p["books_per_student"],
    }


def family_journey(price, years=12, p=None):
    """Cumulative book spend per year for one child: (without, with_passdown) lists."""
    p = {**CENTRAL, **(p or {})}
    b, r, u, fee = p["books_per_student"], p["reuse_rate"], p["used_ratio"], p["fee"]
    buy = b * (r * u * price + (1 - r) * price)
    resale = b * r * u * price * (1 - fee)
    without, with_, a, w = [], [], 0, 0
    for _ in range(years):
        a += b * price
        w += buy - resale
        without.append(a)
        with_.append(w)
    return without, with_
