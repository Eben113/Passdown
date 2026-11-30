# Passdown app

A product-style demo of Passdown: a parent signs in, sees how much of their children's next book lists is already sorted, accepts multi-family swaps, buys used books, lists finished ones and tracks their wallet and impact.

```bash
pip install -r app/requirements.txt
streamlit run app/Home.py        # run from the repo root so .streamlit/config.toml (theme) is picked up
```

**Self-contained:** the app no longer reads `data/` or the notebooks. Everything it needs is in `app/lib/`:
| File | What it does |
|---|---|
| `seed.py` | Builds the demo world for Nigeria, Ghana and Kenya: a signed-in parent with two children, 160 neighbouring families, ~1,300 listings, wallet history. **All people, schools and listings are fictional.** Country figures (median new book price, exchange rate, pupil numbers) come from the analysis. |
| `matching.py` | The real swap engine (2–4 family cycles). The swaps on the home screen are found by it, not hard-coded. |
| `pricing.py` | The calibrated price rule from notebook 05. |
| `impact.py` | The impact model from notebook 06 (used on the Impact page). |
| `ui.py` | Styling and card components. |

**A 60-second demo path:** Home (8 of 9 books on Chidi’s JSS2 list found: ₦12,720 instead of ₦42,120) → Accept a 3-family swap → Add a book to the bag → Shop → Checkout → Sell & swap (live price suggestion) → My kids (list now sorted) → Wallet → Impact.
Use **↺ Reset demo** in the sidebar to start over, and the country picker to switch to Ghana or Kenya.
