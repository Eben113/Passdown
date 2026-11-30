"""Passdown: sell, swap and pass down school books.

Run from the repo root:   streamlit run app/Home.py
All people, schools, listings and transactions in this demo are fictional (app/lib/seed.py).
"""
import os
import sys

import pandas as pd
import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import ui  # noqa: E402
from lib.impact import CENTRAL, CO2_SOURCE, family_journey, impact  # noqa: E402
from lib.pricing import RESIDUAL, suggest_price  # noqa: E402
from lib.seed import COUNTRIES, WHY, build, subjects, title  # noqa: E402

st.set_page_config(page_title="Passdown · school books, passed down", page_icon="📚", layout="wide",
                   initial_sidebar_state="expanded")
st.markdown(ui.CSS, unsafe_allow_html=True)

PAGES = ["🏠 Home", "🛍️ Shop", "🔁 Sell & swap", "🎒 My kids", "👛 Wallet", "🌱 Impact"]


@st.cache_data(show_spinner="Setting up your neighbourhood…")
def load(iso):
    return build(iso)


def toast(msg, icon="✅"):
    if hasattr(st, "toast"):
        st.toast(msg, icon=icon)
    else:
        st.success(msg)


# ---------------- state ----------------
def init_state(iso):
    d = load(iso)
    ss = st.session_state
    ss.iso = iso
    ss.balance = d["balance"]
    ss.tx = list(d["tx"])
    ss.my_listings = [dict(x) for x in d["my_listings"]]
    ss.bag, ss.bought, ss.accepted, ss.declined, ss.alerts = [], set(), set(), set(), set()
    ss.shop_n = 12


if "iso" not in st.session_state:
    init_state("NGA")

# ---------------- sidebar ----------------
with st.sidebar:
    st.markdown('<div class="pd-logo">pass<span>down</span></div>'
                '<div class="pd-demo">School books, passed down.</div>', unsafe_allow_html=True)
    iso = st.selectbox("Country", list(COUNTRIES), index=list(COUNTRIES).index(st.session_state.iso),
                       format_func=lambda k: f"{COUNTRIES[k]['flag']}  {COUNTRIES[k]['name']}")
    if iso != st.session_state.iso:
        init_state(iso)
        st.rerun()

D = load(st.session_state.iso)
C, P, KIDS = D["country"], D["country"]["persona"], D["kids"]
LST = {l["id"]: l for l in D["listings"]}
SS = st.session_state


def money(v):
    return f"{C['symbol']}{v:,.0f}"


with st.sidebar:
    initials = "".join(w[0] for w in P["name"].split())
    st.markdown(f'<div class="pd-me"><div class="pd-av" style="background:#E8772E">{initials}</div>'
                f'<div><div style="font-weight:600">{P["name"]}</div><div class="pd-demo">{P["area"]}, {C["city"]} · '
                f'{len(KIDS)} children</div></div></div>', unsafe_allow_html=True)
    st.markdown(f'<div class="pd-demo">Wallet</div><div class="pd-logo" style="font-size:24px">{money(SS.balance)}</div>',
                unsafe_allow_html=True)
    st.write("")
    if st.button("↺ Reset demo", use_container_width=True):
        init_state(SS.iso)
        st.rerun()
    st.markdown('<div class="pd-demo" style="margin-top:18px">Demo mode: people, schools and listings are fictional. '
                'Prices and country figures come from the Passdown analysis.</div>', unsafe_allow_html=True)


# ---------------- helpers ----------------
def go(page):
    SS.nav = page


def add_to_bag(lid):
    if lid not in SS.bag and lid not in SS.bought:
        SS.bag.append(lid)
        toast(f"Added {LST[lid]['title']} to your bag", "🛍️")


def accept_swap(sid):
    SS.accepted.add(sid)
    sw = next(s for s in D["swaps"] if s["id"] == sid)
    SS.tx.append(("Today", f"Swap confirmed · {sw['get']}", 0))
    toast("Swap confirmed. Handover at the school gate on Friday, 4 pm.", "🔁")


def decline_swap(sid):
    SS.declined.add(sid)
    toast("Swap declined. We’ll keep looking.", "👌")


def checkout():
    total = sum(LST[i]["price"] for i in SS.bag if LST[i]["mode"] != "donate")
    from_wallet = min(SS.balance, total)
    SS.balance -= from_wallet
    for i in SS.bag:
        SS.bought.add(i)
        SS.tx.append(("Today", f"Bought used · {LST[i]['title']}", -LST[i]["price"] if LST[i]["mode"] != "donate" else 0))
    n = len(SS.bag)
    SS.bag = []
    extra = f" and {money(total - from_wallet)} by transfer" if total > from_wallet else ""
    toast(f"Order placed: {n} books. Paid {money(from_wallet)} from your wallet{extra}. Pick up at the school gate.", "🎉")


def kid_rows(k):
    """Child's list with live status (swaps accepted, books bought)."""
    out = []
    bought_titles = {LST[i]["title"] for i in SS.bought}
    swap_by_get = {s["get"]: s for s in D["swaps"]}
    for r in k["list"]:
        r = dict(r)
        sw = swap_by_get.get(r["title"])
        if sw and sw["id"] in SS.accepted:
            r.update(status="done", detail=f"Swap confirmed · handover at {sw['school']}")
        elif sw and sw["id"] in SS.declined:
            r.update(status="new", cost=C["new_price"], detail="Swap declined · looking for another copy")
        elif r["title"] in bought_titles:
            r.update(status="done", detail="Bought used · pick up at the school gate")
        out.append(r)
    return out


def summary(k):
    rows = kid_rows(k)
    new_total = C["new_price"] * len(rows)
    pd_total = sum(r["cost"] for r in rows)
    found = sum(r["status"] != "new" for r in rows)
    return rows, new_total, pd_total, found


# ---------------- navigation ----------------
st.radio("Navigate", PAGES, horizontal=True, key="nav", label_visibility="collapsed")
page = SS.nav
st.write("")

# ================= HOME =================
if page == PAGES[0]:
    k = KIDS[0]
    rows, new_total, pd_total, found = summary(k)
    pct = found / len(rows)
    left, right = st.columns([1.7, 1])
    with left:
        st.markdown(
            f'<div class="pd-hero"><div class="pd-blob"></div><div class="pd-eyebrow">Back to school · {C["term"]}</div>'
            f'<h2>{k["name"]} moves up to {k["to"]}.</h2>'
            f'<p>We found <b style="color:#fff">{found} of {len(rows)} books</b> on the list near you. '
            f'Pay <b style="color:#fff">{money(pd_total)}</b> instead of {money(new_total)}.</p>'
            f'<div class="pd-bar"><div style="width:{pct*100:.0f}%"></div></div>'
            f'<p style="font-size:14px">{pct*100:.0f}% of the list sorted · you save {money(new_total - pd_total)} '
            f'({(1 - pd_total / new_total) * 100:.0f}%)</p></div>', unsafe_allow_html=True)
        b1, b2, _ = st.columns([1, 1, 1.2])
        b1.button(f"See {k['name']}’s list", type="primary", on_click=go, args=(PAGES[3],), use_container_width=True)
        b2.button("Shop used books", on_click=go, args=(PAGES[1],), use_container_width=True)
    with right:
        k2 = KIDS[1]
        rows2, n2, p2, f2 = summary(k2)
        st.markdown(f'<div class="pd-card" style="height:100%"><div class="pd-eyebrow">Also moving up</div>'
                    f'<h3 style="margin:6px 0 2px 0">{k2["name"]} · {k2["from"]} → {k2["to"]}</h3>'
                    f'<div style="color:#5B6577;font-size:14px">{f2} of {len(rows2)} books found · '
                    f'{money(p2)} instead of {money(n2)}</div>'
                    f'<div style="height:16px"></div><div class="pd-eyebrow">Your finished books</div>'
                    f'<div style="color:#13233F;font-size:15px;margin-top:6px"><b>{sum(1 for l in SS.my_listings if l["status"] == "Listed")}</b> listed · '
                    f'<b>{sum(l["interested"] for l in SS.my_listings if l["status"] == "Listed")}</b> families nearby want them</div></div>',
                    unsafe_allow_html=True)
        st.button("List more books", on_click=go, args=(PAGES[2],), use_container_width=True)

    st.write("")
    S = D["stats"]
    t = st.columns(4)
    t[0].markdown(ui.tile("👛", money(SS.balance), "wallet credit for next term"), unsafe_allow_html=True)
    t[1].markdown(ui.tile("💸", money(S["saved_year"]), "saved this school year vs buying new"), unsafe_allow_html=True)
    t[2].markdown(ui.tile("📚", S["books_passed"], "books your family has passed down"), unsafe_allow_html=True)
    t[3].markdown(ui.tile("🌱", f"{S['co2_kg']} kg", f"CO₂e avoided · {S['paper_kg']} kg of paper kept in use"), unsafe_allow_html=True)

    pending = [s for s in D["swaps"] if s["id"] not in SS.accepted | SS.declined]
    st.markdown(f"### 🔁 Swaps ready for you ({len(pending)})")
    if not pending:
        st.markdown('<div class="pd-card">All caught up. New swaps appear as families list their books.</div>', unsafe_allow_html=True)
    for s in pending:
        with st.container():
            c1, c2 = st.columns([4, 1.1])
            with c1:
                st.markdown(f'<div class="pd-card"><div class="pd-eyebrow">{len(s["chain"])}-family swap · within {s["km"]} km</div>'
                            f'{ui.chain(s["chain"])}'
                            f'<div style="font-size:14px;color:#5B6577;margin-top:6px">You give <b>{s["give"]}</b> and get '
                            f'<b>{s["get"]}</b>. No money changes hands. Handover at {s["school"]}, Friday 4 pm.</div></div>',
                            unsafe_allow_html=True)
            with c2:
                st.write(""); st.write("")
                st.button("Accept swap", key=f"acc{s['id']}", type="primary", on_click=accept_swap, args=(s["id"],), use_container_width=True)
                st.button("Not now", key=f"dec{s['id']}", on_click=decline_swap, args=(s["id"],), use_container_width=True)

    st.markdown("### 🛍️ Picked for your lists")
    picks = [LST[r["listing"]] for kk in KIDS for r in kid_rows(kk) if r["status"] == "used" and r.get("listing")][:4]
    cols = st.columns(4)
    for c, l in zip(cols, picks):
        with c:
            st.markdown(ui.book_card(l, money, C["new_price"]), unsafe_allow_html=True)
            in_bag = l["id"] in SS.bag
            st.button("In your bag ✓" if in_bag else "Add to bag", key=f"hp{l['id']}", disabled=in_bag,
                      on_click=add_to_bag, args=(l["id"],), use_container_width=True)
    cm = D["community"]
    st.write("")
    st.markdown(f'<div class="pd-banner">🏙️ <b>{C["city"]} this term:</b> {cm["families"]:,} families · '
                f'{cm["books"]:,} books passed down · {money(cm["saved"])} kept in parents’ pockets</div>', unsafe_allow_html=True)

# ================= SHOP =================
elif page == PAGES[1]:
    st.markdown(f"## Used school books in {C['city']}")
    bag_total = sum(LST[i]["price"] for i in SS.bag if LST[i]["mode"] != "donate")
    if SS.bag:
        b1, b2 = st.columns([3, 1])
        b1.markdown(f'<div class="pd-banner">🛍️ <b>{len(SS.bag)} in your bag</b> · {money(bag_total)} · you save '
                    f'{money(len(SS.bag) * C["new_price"] - bag_total)} vs new · paid from your wallet first</div>', unsafe_allow_html=True)
        b2.button("Checkout", type="primary", on_click=checkout, use_container_width=True)
    f1, f2, f3, f4 = st.columns([2.2, 1.4, 1.4, 1.2])
    q = f1.text_input("Search", placeholder="Search a subject, e.g. Mathematics", label_visibility="collapsed")
    targets = {kk["to"] for kk in KIDS}
    cls_opts = ["For my kids’ next classes"] + C["classes"]
    cls = f2.selectbox("Class", cls_opts, label_visibility="collapsed")
    cond = f3.selectbox("Condition", ["Any condition", "New", "Good", "Fair", "Poor"], label_visibility="collapsed")
    sort = f4.selectbox("Sort", ["Nearest", "Cheapest", "Newest"], label_visibility="collapsed")
    items = [l for l in D["listings"] if l["id"] not in SS.bought]
    items = [l for l in items if (l["class"] in targets if cls == cls_opts[0] else l["class"] == cls)]
    if q:
        items = [l for l in items if q.lower() in l["title"].lower()]
    if cond != "Any condition":
        items = [l for l in items if l["condition"] == cond.lower()]
    items.sort(key={"Nearest": lambda l: l["km"], "Cheapest": lambda l: l["price"], "Newest": lambda l: l["days"]}[sort])
    st.caption(f"{len(items)} books · new price for comparison: {money(C['new_price'])}")
    shown = items[:SS.shop_n]
    for i in range(0, len(shown), 4):
        cols = st.columns(4)
        for c, l in zip(cols, shown[i:i + 4]):
            with c:
                st.markdown(ui.book_card(l, money, C["new_price"]), unsafe_allow_html=True)
                in_bag = l["id"] in SS.bag
                label = "In your bag ✓" if in_bag else ("Request swap" if l["mode"] == "swap" else ("Claim free" if l["mode"] == "donate" else "Add to bag"))
                st.button(label, key=f"sh{l['id']}", disabled=in_bag, on_click=add_to_bag, args=(l["id"],), use_container_width=True)
    if len(items) > SS.shop_n:
        if st.button("Show more books", use_container_width=True):
            SS.shop_n += 12
            st.rerun()

# ================= SELL & SWAP =================
elif page == PAGES[2]:
    st.markdown("## Pass on a finished book")
    st.caption("List it in under a minute. We suggest a fair price and find families who need it.")
    left, right = st.columns([1.2, 1])
    with left:
        kid = st.selectbox("Whose book is it?", [f"{kk['name']} · finished {kk['from']}" for kk in KIDS])
        kk = KIDS[[f"{x['name']} · finished {x['from']}" for x in KIDS].index(kid)]
        subj = st.selectbox("Subject", subjects(kk["grade"]))
        cond = st.select_slider("Condition", ["poor", "fair", "good", "new"], value="good",
                                help="New: unused · Good: clean, no missing pages · Fair: some writing or wear · Poor: torn or heavily marked")
        age = st.slider("Years since this edition came out", 0, 8, 1)
        mode = st.radio("I want to", ["Sell", "Swap", "Donate"], horizontal=True, key="sell_mode")
    t = title(subj, kk["from"])
    low, sug, high = suggest_price(C["new_price"], cond, age)
    need = sum(1 for f in D["families"].values() if t in f["wants"])
    with right:
        preview = {"subject": subj, "class": kk["from"], "condition": cond, "price": sug, "seller": P["first"],
                   "area": P["area"], "km": 0, "mode": mode.lower()}
        st.markdown(ui.book_card(preview, money, C["new_price"]), unsafe_allow_html=True)
        if mode == "Sell":
            st.markdown(f'<div class="pd-card"><div class="pd-eyebrow">Suggested price</div>'
                        f'<div class="pd-display" style="font-size:34px;font-weight:700">{money(sug)}</div>'
                        f'<div style="color:#5B6577;font-size:14px">Fair range {money(low)}–{money(high)} · '
                        f'{RESIDUAL[cond]*100:.0f}% of the {money(C["new_price"])} new price for “{cond}”</div></div>', unsafe_allow_html=True)
        st.markdown(f'<div class="pd-banner" style="margin-top:10px">👪 <b>{need} families</b> near you need '
                    f'{subj} for {kk["from"]} this term.</div>', unsafe_allow_html=True)
        if st.button({"Sell": f"List for {money(sug)}", "Swap": "Offer for swap", "Donate": "Donate this book"}[mode],
                     type="primary", use_container_width=True):
            SS.my_listings.insert(0, {"title": t, "subject": subj, "class": kk["from"], "condition": cond,
                                      "price": 0 if mode != "Sell" else sug, "status": {"Sell": "Listed", "Swap": "Swapping", "Donate": "Donating"}[mode],
                                      "interested": need})
            toast({"Sell": f"Listed! {need} families nearby have been notified.",
                   "Swap": "Offered for swap. We’ll match you with a family that has a book you need.",
                   "Donate": "Thank you! A family on the donation list will collect it at school."}[mode], "📚")
    st.markdown("### Your listings")
    status_kind = {"Sold": "good", "Reserved": "fair", "Listed": "new", "Swapping": "swap", "Donating": "donate"}
    html = "".join(ui.row(l["subject"], l["title"], f"{l['condition'].title()} · {l['interested']} families interested",
                          money(l["price"]) if l["price"] else "—", ui.chip(l["status"], status_kind.get(l["status"], "new")))
                   for l in SS.my_listings)
    st.markdown(f'<div class="pd-card">{html}</div>', unsafe_allow_html=True)

# ================= MY KIDS =================
elif page == PAGES[3]:
    st.markdown("## My kids’ book lists")
    tabs = st.tabs([f"{kk['name']} · {kk['to']}" for kk in KIDS])
    for tab, kk in zip(tabs, KIDS):
        with tab:
            rows, new_total, pd_total, found = summary(kk)
            a, b, c = st.columns(3)
            a.markdown(ui.tile("📋", f"{found}/{len(rows)}", f"books found for {kk['to']}"), unsafe_allow_html=True)
            b.markdown(ui.tile("🏷️", money(pd_total), f"with Passdown · {money(new_total)} buying new"), unsafe_allow_html=True)
            c.markdown(ui.tile("💸", f"{(1 - pd_total / new_total) * 100:.0f}%", f"saved on this list · {money(new_total - pd_total)}"), unsafe_allow_html=True)
            st.write("")
            for r in rows:
                kind = {"swap": ("Swap ready", "status-swap"), "used": ("Used nearby", "status-used"),
                        "new": ("Not found yet", "status-new"), "done": ("Sorted ✓", "good")}[r["status"]]
                amt = "Free" if r["status"] in ("swap",) or (r["status"] == "done" and r["cost"] == 0) else money(r["cost"])
                c1, c2 = st.columns([5, 1.2])
                c1.markdown(ui.row(r["subject"], r["title"], r["detail"], amt, ui.chip(*kind)), unsafe_allow_html=True)
                with c2:
                    if r["status"] == "used":
                        lid = r["listing"]
                        st.button("In bag ✓" if lid in SS.bag else "Add to bag", key=f"k{kk['name']}{lid}",
                                  disabled=lid in SS.bag, on_click=add_to_bag, args=(lid,), use_container_width=True)
                    elif r["status"] == "swap":
                        st.button("Review swap", key=f"rs{kk['name']}{r['title']}", on_click=go, args=(PAGES[0],), use_container_width=True)
                    elif r["status"] == "new":
                        on = r["title"] in SS.alerts
                        if st.button("Alert set ✓" if on else "Alert me", key=f"al{kk['name']}{r['title']}", disabled=on, use_container_width=True):
                            SS.alerts.add(r["title"])
                            toast(f"We’ll tell you when {r['title']} is listed nearby.", "🔔")
                            st.rerun()
            st.markdown(f"#### Cost of books from {kk['to']} to the final year")
            years = C["classes"][kk["grade"] + 1:]
            without, with_ = family_journey(C["new_price"], len(years))
            chart = pd.DataFrame({"Buying new": without, "With Passdown": with_}, index=pd.Index(range(len(years)), name="year"))
            try:
                st.line_chart(chart, color=["#B8BEC9", "#E8772E"], height=260)
            except TypeError:
                st.line_chart(chart, height=260)
            st.caption(f"{' → '.join([years[0], years[-1]])} · {money(without[-1] - with_[-1])} saved "
                       f"({(1 - with_[-1] / without[-1]) * 100:.0f}%) by buying used and selling on each year.")

# ================= WALLET =================
elif page == PAGES[4]:
    st.markdown("## Wallet")
    a, b = st.columns([1.3, 1])
    with a:
        st.markdown(f'<div class="pd-balance"><div class="l">Available credit</div><div class="v">{money(SS.balance)}</div>'
                    f'<div class="l">Earned from books your family finished. Applied automatically to next term’s list.</div></div>',
                    unsafe_allow_html=True)
    with b:
        st.write("")
        if st.button(f"Withdraw to {C['payout']}", type="primary", use_container_width=True):
            toast("Demo: withdrawals are switched off in this preview.", "ℹ️")
        st.toggle("Use credit automatically at checkout", value=True)
        st.caption("Passdown keeps 5% of each sale. Swaps and donations are always free.")
    st.markdown("### Activity")
    html = ""
    for date, desc, amt in reversed(SS.tx):
        kind, _, rest = desc.partition(" · ")
        subj = rest.split(" · ")[0] if rest else ""
        known = set(subjects(0)) | set(subjects(8))
        subj = subj if subj in known else "Wallet"
        sign = "+" if amt > 0 else ("−" if amt < 0 else "")
        colour = "#0B7A55" if amt > 0 else "#13233F"
        html += ui.row(subj, desc, date,
                       f'<span style="color:{colour}">{sign}{money(abs(amt)) if amt else "Free"}</span>')
    st.markdown(f'<div class="pd-card">{html}</div>', unsafe_allow_html=True)

# ================= IMPACT =================
elif page == PAGES[5]:
    S, cm = D["stats"], D["community"]
    st.markdown("## Your impact")
    t = st.columns(4)
    t[0].markdown(ui.tile("📚", S["books_passed"], "books passed down by your family"), unsafe_allow_html=True)
    t[1].markdown(ui.tile("💸", money(S["saved_year"]), "saved this school year"), unsafe_allow_html=True)
    t[2].markdown(ui.tile("🌱", f"{S['co2_kg']} kg", "CO₂e avoided"), unsafe_allow_html=True)
    t[3].markdown(ui.tile("📄", f"{S['paper_kg']} kg", "paper kept in use"), unsafe_allow_html=True)
    st.write("")
    st.markdown(f'<div class="pd-banner">🏙️ Together, {cm["families"]:,} families in {C["city"]} passed down '
                f'{cm["books"]:,} books this term and kept {money(cm["saved"])} in parents’ pockets.</div>', unsafe_allow_html=True)
    st.markdown("### Why it matters")
    w = st.columns(3)
    for c, (v, l) in zip(w, WHY):
        c.markdown(f'<div class="pd-why"><div class="v">{v}</div><div class="l">{l}</div></div>', unsafe_allow_html=True)
    st.write("")
    with st.expander(f"For partners: what Passdown could do across {C['name']}"):
        adoption = st.slider("Share of pupils’ families using Passdown", 1, 20, 5, format="%d%%") / 100
        r = impact(C["students"], C["new_price"], adoption)
        m = st.columns(4)
        m[0].metric("Pupils reached", f"{r['pupils_reached']/1e6:.1f}M")
        m[1].metric("New books not printed / yr", f"{r['new_books_avoided']/1e6:.1f}M")
        m[2].metric("Saved by families / yr", f"${r['household_savings']/C['fx']/1e6:,.0f}M")
        m[3].metric("CO₂e avoided / yr", f"{r['co2_t']:,.0f} t")
        st.caption(f"{C['students']/1e6:.1f}M primary and secondary pupils (World Bank WDI) · {money(C['new_price'])} median new "
                   f"book price (market scan, Nov 2026) · {CENTRAL['books_per_student']} books a year, "
                   f"{CENTRAL['reuse_rate']*100:.0f}% reused · {CO2_SOURCE}")
