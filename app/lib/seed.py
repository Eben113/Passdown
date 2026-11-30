"""Deterministic DEMO data for the Passdown app.

Everything here is invented for demonstration: people, schools, listings and
transactions are fictional. Country figures (book prices, exchange rates,
pupil numbers) come from the project's analysis (World Bank WDI, market scan
of 29 Nov 2026).
"""
import random
from collections import defaultdict

import networkx as nx

from .matching import build_graph
from .pricing import suggest_price

PRI_SUBJECTS = ["Mathematics", "English", "Basic Science", "Social Studies", "Verbal Reasoning", "Quantitative Reasoning"]
SEC_SUBJECTS = ["Mathematics", "English", "Basic Science", "Social Studies", "Civic Education", "Agricultural Science",
                "Business Studies", "Computer Studies", "French"]
SUBJECT_STYLE = {  # cover colour, short label
    "Mathematics": ("#257DE0", "MATHS"), "English": ("#E8772E", "ENG"), "Basic Science": ("#00A383", "SCI"),
    "Social Studies": ("#7B5CE6", "SOC"), "Civic Education": ("#D9467A", "CIV"), "Agricultural Science": ("#4C9A2A", "AGRIC"),
    "Business Studies": ("#C98A00", "BUS"), "Computer Studies": ("#1E3A66", "ICT"), "French": ("#3D7EA6", "FR"),
    "Verbal Reasoning": ("#B4532A", "VERBAL"), "Quantitative Reasoning": ("#2E7D8C", "QUANT"),
}
COUNTRY_SUBJECTS = {
    "GHA": (["Mathematics", "English", "Science", "Our World Our People", "RME", "Creative Arts"],
            ["Mathematics", "English", "Integrated Science", "Social Studies", "RME", "Computing", "French", "Career Technology"]),
    "KEN": (["Mathematics", "English", "Kiswahili", "Science & Technology", "Social Studies", "CRE"],
            ["Mathematics", "English", "Kiswahili", "Integrated Science", "Social Studies", "Agriculture", "Pre-Technical Studies", "Computer Science"]),
}
_EXTRA = ["#257DE0", "#E8772E", "#00A383", "#7B5CE6", "#D9467A", "#4C9A2A", "#C98A00", "#1E3A66", "#3D7EA6", "#B4532A"]


def style(subject):
    """Cover colour and short label for any subject."""
    if subject in SUBJECT_STYLE:
        return SUBJECT_STYLE[subject]
    colour = _EXTRA[sum(map(ord, subject)) % len(_EXTRA)]
    words = subject.replace("&", "").split()
    label = words[0][:6].upper() if len(words) == 1 else "".join(w[0] for w in words[:3]).upper()
    return colour, label


CONDITIONS = ["new", "good", "good", "good", "fair", "fair", "poor"]

COUNTRIES = {
    "NGA": {
        "name": "Nigeria", "flag": "🇳🇬", "currency": "NGN", "symbol": "₦", "fx": 1478.97, "new_price": 4680,
        "students": 48_614_196, "city": "Lagos",
        "areas": ["Yaba", "Surulere", "Ikeja", "Lekki", "Gbagada", "Ajah", "Ikorodu", "Festac"],
        "classes": [f"Primary {i}" for i in range(1, 7)] + ["JSS1", "JSS2", "JSS3", "SSS1", "SSS2", "SSS3"],
        "first_names": ["Tunde", "Ngozi", "Bisi", "Emeka", "Funmi", "Kelechi", "Sade", "Ifeanyi", "Yetunde", "Chuka",
                        "Halima", "Segun", "Nkechi", "Bola", "Musa", "Ada", "Femi", "Zainab", "Obinna", "Kemi"],
        "schools": ["Sunrise Academy", "Palmgrove College", "Bright Star School", "Lagoon View Secondary", "Hilltop Grammar School"],
        "persona": {"name": "Adaeze Okafor", "first": "Adaeze", "area": "Yaba", "school": "Palmgrove College",
                    "kids": [("Chidi", 6), ("Amara", 3)]},
        "payout": "your bank or mobile wallet", "term": "September term",
    },
    "GHA": {
        "name": "Ghana", "flag": "🇬🇭", "currency": "GHS", "symbol": "GH₵", "fx": 14.18, "new_price": 80,
        "students": 8_318_535, "city": "Accra",
        "areas": ["Osu", "Madina", "East Legon", "Dansoman", "Tema", "Kasoa", "Adenta", "Achimota"],
        "classes": [f"Basic {i}" for i in range(1, 7)] + ["JHS1", "JHS2", "JHS3", "SHS1", "SHS2", "SHS3"],
        "first_names": ["Kofi", "Ama", "Yaw", "Abena", "Kwesi", "Efua", "Kojo", "Adwoa", "Kwabena", "Akua",
                        "Fiifi", "Esi", "Nana", "Afia", "Kwaku", "Araba", "Selorm", "Dzifa", "Mensah", "Yaa"],
        "schools": ["Sunrise Academy", "Palmgrove School", "Bright Star Basic", "Coastline Senior High", "Hilltop International"],
        "persona": {"name": "Akosua Mensah", "first": "Akosua", "area": "Madina", "school": "Bright Star Basic",
                    "kids": [("Kwame", 6), ("Esi", 3)]},
        "payout": "your mobile money wallet", "term": "new academic year",
    },
    "KEN": {
        "name": "Kenya", "flag": "🇰🇪", "currency": "KES", "symbol": "KSh", "fx": 134.82, "new_price": 570,
        "students": 14_780_669, "city": "Nairobi",
        "areas": ["Westlands", "Kilimani", "Kasarani", "Embakasi", "Ruaka", "South B", "Rongai", "Kileleshwa"],
        "classes": [f"Grade {i}" for i in range(1, 13)],
        "first_names": ["Wanjiru", "Otieno", "Akinyi", "Kamau", "Njeri", "Mwangi", "Atieno", "Kiprop", "Wambui", "Ochieng",
                        "Chebet", "Mutua", "Nyambura", "Kibet", "Auma", "Njoroge", "Wairimu", "Omondi", "Jepkosgei", "Maina"],
        "schools": ["Sunrise Academy", "Palmgrove School", "Bright Star Junior", "Ridgeview Secondary", "Hilltop Comprehensive"],
        "persona": {"name": "Wanjiru Kamau", "first": "Wanjiru", "area": "Kilimani", "school": "Ridgeview Secondary",
                    "kids": [("Brian", 6), ("Achieng", 3)]},
        "payout": "your mobile money wallet", "term": "January term",
    },
}

# Region-level findings from the analysis (notebooks 02, 04, 06)
WHY = [("102M", "children out of school in Sub-Saharan Africa, 40% of the world total"),
       ("48 pts", "median drop in enrolment from primary to secondary school"),
       ("58%", "less spent on books by a family that passes them down, Primary 1 to final year")]


_ISO = {"iso": "NGA"}


def subjects(grade, iso=None):
    pri, sec = COUNTRY_SUBJECTS.get(iso or _ISO["iso"], (PRI_SUBJECTS, SEC_SUBJECTS))
    return pri if grade < 6 else sec


def title(subject, cls):
    return f"{subject} · {cls}"


def build(iso, n_families=160, seed=7):
    """All demo data for one country."""
    C = COUNTRIES[iso]
    _ISO["iso"] = iso
    rng = random.Random(f"{iso}-{seed}")
    classes, P = C["classes"], C["persona"]

    # ---- community families (fictional) ----
    families, listings = {}, []
    for i in range(n_families):
        fid = f"f{i:03d}"
        name = rng.choice(C["first_names"])
        kids = rng.choices([1, 2, 3], weights=[0.5, 0.38, 0.12])[0]
        grades = sorted(rng.sample(range(0, len(classes) - 1), kids))
        area = rng.choice(C["areas"])
        has = {title(s, classes[g]) for g in grades for s in subjects(g) if rng.random() < 0.7}
        wants = {title(s, classes[g + 1]) for g in grades for s in subjects(g + 1) if rng.random() < 0.75}
        families[fid] = {"name": name, "area": area, "school": rng.choice(C["schools"]), "has": has, "wants": wants,
                         "city": C["city"], "km": round(rng.uniform(0.4, 7.5), 1)}
        for t in has:
            subj, cls = t.split(" · ")
            cond = rng.choice(CONDITIONS)
            low, sug, high = suggest_price(C["new_price"], cond, rng.randint(0, 4))
            listings.append({"id": f"L{len(listings):05d}", "family": fid, "seller": name, "area": area,
                             "school": families[fid]["school"], "km": families[fid]["km"], "subject": subj, "class": cls,
                             "grade": classes.index(cls), "title": t, "condition": cond, "price": max(sug, round(C["new_price"] * 0.15, -1)),
                             "mode": rng.choices(["sell", "swap", "donate"], weights=[0.7, 0.22, 0.08])[0],
                             "days": rng.randint(0, 20)})

    # ---- the signed-in parent ----
    kids = []
    me_has, me_wants = set(), set()
    for kname, g in P["kids"]:
        kids.append({"name": kname, "grade": g, "from": classes[g], "to": classes[g + 1]})
        me_has |= {title(s, classes[g]) for s in subjects(g)}
        me_wants |= {title(s, classes[g + 1]) for s in subjects(g + 1)}
    families["me"] = {"name": P["first"], "area": P["area"], "school": P["school"], "has": me_has, "wants": me_wants,
                      "city": C["city"], "km": 0}

    # ---- swaps for the parent, found by the real matching engine ----
    swaps = find_my_swaps(families, rng)
    swap_get = {s["get"] for s in swaps}
    swap_give = {s["give"] for s in swaps}

    # ---- each child's list for next class ----
    by_title = defaultdict(list)
    for l in listings:
        if l["mode"] != "donate":
            by_title[l["title"]].append(l)
    for k in kids:
        rows = []
        subs = subjects(k["grade"] + 1)
        gap = rng.choice([s_ for s_ in subs if title(s_, k["to"]) not in swap_get])
        for s in subs:
            t = title(s, k["to"])
            if s == gap:
                rows.append({"title": t, "subject": s, "status": "new", "cost": C["new_price"],
                             "detail": "No used copy nearby yet · we’ll alert you", "km": None})
            elif t in swap_get:
                sw = next(x for x in swaps if x["get"] == t)
                rows.append({"title": t, "subject": s, "status": "swap", "cost": 0, "detail": f"{len(sw['chain'])}-way swap ready", "km": sw["km"]})
            elif by_title.get(t):
                best = min(by_title[t], key=lambda l: (l["price"], l["km"]))
                rows.append({"title": t, "subject": s, "status": "used", "cost": best["price"],
                             "detail": f"{best['condition'].title()} · {best['seller']} · {best['area']}", "km": best["km"], "listing": best["id"]})
            else:
                rows.append({"title": t, "subject": s, "status": "new", "cost": C["new_price"], "detail": "No used copy nearby yet", "km": None})
        k["list"] = rows

    # ---- the parent's own listings (finished books) ----
    my_listings = []
    statuses = ["Sold", "Sold", "Reserved", "Listed", "Listed", "Listed"]
    for i, t in enumerate(sorted(me_has - swap_give)[:9]):
        subj, cls = t.split(" · ")
        cond = ["good", "good", "fair", "new"][i % 4]
        price = suggest_price(C["new_price"], cond, 1)[1]
        st = statuses[i % len(statuses)]
        want_n = sum(1 for f in families.values() if t in f["wants"])
        my_listings.append({"title": t, "subject": subj, "class": cls, "condition": cond, "price": price, "status": st,
                            "interested": want_n})

    # ---- wallet history (earlier this school year) ----
    np_ = C["new_price"]
    tx = [
        ("12 Sep", "Sold · " + title("Mathematics", classes[kids[0]["grade"] - 1]), +round(np_ * 0.62, -1)),
        ("12 Sep", "Sold · " + title("English", classes[kids[0]["grade"] - 1]), +round(np_ * 0.55, -1)),
        ("14 Sep", "Bought used · " + title(subjects(kids[0]["grade"])[2], kids[0]["from"]), -round(np_ * 0.6, -1)),
        ("15 Sep", "Swap · " + title(subjects(kids[1]["grade"])[3], kids[1]["from"]), 0),
        ("02 Oct", "Sold · " + title(subjects(kids[1]["grade"])[4], classes[kids[1]["grade"] - 1]), +round(np_ * 0.5, -1)),
        ("19 Oct", "Withdrawn to " + C["payout"].replace("your ", ""), -round(np_ * 0.8, -1)),
        ("08 Nov", "Sold · " + title(subjects(kids[0]["grade"])[4], classes[kids[0]["grade"] - 1]), +round(np_ * 0.6, -1)),
        ("21 Nov", "Donated · " + title(subjects(kids[1]["grade"])[5], classes[kids[1]["grade"] - 1]), 0),
    ]
    sold_now = sum(l["price"] for l in my_listings if l["status"] == "Sold")
    tx.append(("27 Nov", f"Sold · {sum(1 for l in my_listings if l['status'] == 'Sold')} books from {kids[0]['from']}", sold_now))
    balance = sum(a for _, _, a in tx)

    passed = 14
    stats = {"books_passed": passed, "saved_year": round(np_ * 8.9, -2), "paper_kg": round(passed * 0.4, 1),
             "co2_kg": round(passed * 0.4 * 2.4, 1)}
    community = {"families": 2418 if iso == "NGA" else 1306, "books": 11960 if iso == "NGA" else 6420,
                 "saved": round((11960 if iso == "NGA" else 6420) * np_ * 0.8, -3)}
    return {"country": C, "families": families, "listings": listings, "kids": kids, "swaps": swaps,
            "my_listings": my_listings, "tx": tx, "balance": balance, "stats": stats, "community": community}


def find_my_swaps(families, rng, max_swaps=3):
    """Cycles through 'me' in the swap graph (2–4 families), one book each way, distinct books."""
    G = build_graph(families)
    # keep the neighbourhood of 'me' small enough to enumerate quickly
    out_n = nx.single_source_shortest_path_length(G, "me", cutoff=3)
    in_n = nx.single_source_shortest_path_length(G.reverse(copy=False), "me", cutoff=3)
    H = G.subgraph(set(out_n) & set(in_n))
    found = []
    for c in nx.simple_cycles(H, length_bound=4):
        if "me" in c:
            i = c.index("me")
            found.append(c[i:] + c[:i])
        if len(found) > 4000:
            break
    found.sort(key=lambda c: (abs(len(c) - 3), rng.random()))   # 3-way swaps make the best demo, then 2 and 4
    swaps, gives, gets, used = [], set(), set(), set()
    for c in found:
        give = G["me"][c[1]]["titles"][0]
        get = G[c[-1]]["me"]["titles"][0]
        if give in gives or get in gets or used & set(c[1:]):
            continue
        chain = []
        for a, b in zip(c, c[1:] + c[:1]):
            chain.append({"from": families[a]["name"] if a != "me" else "You",
                          "to": families[b]["name"] if b != "me" else "You",
                          "book": G[a][b]["titles"][0]})
        swaps.append({"id": f"S{len(swaps)+1}", "give": give, "get": get, "chain": chain,
                      "km": max(families[n]["km"] for n in c[1:]), "school": families[c[-1]]["school"]})
        gives.add(give); gets.add(get); used |= set(c[1:])
        if len(swaps) >= max_swaps:
            break
    return swaps
