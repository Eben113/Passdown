"""Multi-party swap matching for Passdown.

Each family HAS some books (from the class their child just finished) and WANTS
others (for the class their child is entering). We build a directed graph with an
edge A -> B when A has a book B wants. Every cycle up to length 4 is a feasible
swap (2-way, 3-way, 4-way) in which every family gives one book and receives one.
We then choose a set of non-overlapping cycles that covers as many families as
possible: the same approach as kidney-exchange matching.
"""
from collections import defaultdict

import networkx as nx


def build_graph(families):
    """families: dict family_id -> {'has': set(titles), 'wants': set(titles), 'city': str}"""
    who_wants = defaultdict(set)
    for f, d in families.items():
        for t in d["wants"]:
            who_wants[(d.get("city"), t)].add(f)
    G = nx.DiGraph()
    G.add_nodes_from(families)
    for a, d in families.items():
        for t in d["has"]:
            for b in who_wants.get((d.get("city"), t), ()):
                if b != a:
                    if G.has_edge(a, b):
                        G[a][b]["titles"].append(t)
                    else:
                        G.add_edge(a, b, titles=[t])
    return G


def find_cycles(G, max_len=4, limit=200_000):
    cycles = []
    for c in nx.simple_cycles(G, length_bound=max_len):
        cycles.append(c)
        if len(cycles) >= limit:
            break
    return cycles


def select_swaps(G, cycles):
    """Greedy max-coverage of disjoint cycles: longer cycles first (they help more families),
    then cycles whose members have the fewest alternatives (hardest to match)."""
    degree = {n: G.in_degree(n) + G.out_degree(n) for n in G}
    ranked = sorted(cycles, key=lambda c: (-len(c), sum(degree[n] for n in c)))
    used, chosen = set(), []
    for c in ranked:
        if used.isdisjoint(c):
            chosen.append(c)
            used.update(c)
    return chosen


def describe(G, cycle):
    """Human-readable swap: list of (giver, receiver, title)."""
    steps = []
    for i, a in enumerate(cycle):
        b = cycle[(i + 1) % len(cycle)]
        steps.append((a, b, G[a][b]["titles"][0]))
    return steps


def match(families, max_len=4):
    G = build_graph(families)
    cycles = find_cycles(G, max_len)
    chosen = select_swaps(G, cycles)
    matched = {n for c in chosen for n in c}
    stats = {
        "families": len(families), "possible_edges": G.number_of_edges(), "candidate_cycles": len(cycles),
        "swaps": len(chosen), "families_matched": len(matched),
        "match_rate": len(matched) / max(1, len(families)),
        "by_size": {k: sum(1 for c in chosen if len(c) == k) for k in range(2, max_len + 1)},
    }
    return G, chosen, stats


def match_rounds(families, rounds=5, max_len=4):
    """Repeat matching: after each round, swapped titles leave both 'has' and 'wants'.
    Returns list of (round, steps) and summary stats including books swapped."""
    fam = {k: {"has": set(v["has"]), "wants": set(v["wants"]), "city": v.get("city")} for k, v in families.items()}
    total_wants = sum(len(v["wants"]) for v in fam.values())
    log, books = [], 0
    for r in range(1, rounds + 1):
        G, chosen, _ = match(fam, max_len)
        if not chosen:
            break
        for c in chosen:
            steps = describe(G, c)
            log.append((r, steps))
            for giver, receiver, title in steps:
                fam[giver]["has"].discard(title)
                fam[receiver]["wants"].discard(title)
                books += 1
    return log, {"rounds_run": r, "swaps": len(log), "books_swapped": books, "total_wants": total_wants,
                 "share_of_wants_met_by_swaps": books / max(1, total_wants),
                 "families_in_a_swap": len({g for _, s in log for g, _, _ in s})}
