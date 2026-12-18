def dependencies(ps):
    totals = {}
    edges = set()
    for p in ps:
        for k in ("asset", "backing", "pool", "feed", "borrowing"):
            key = k + " / " + getattr(p, k)
            parent = "asset / " + p.asset if k == "backing" else p.name
            edges.add((parent, key))
            totals[key] = totals.get(key, 0) + (p.debt if k == "borrowing" else p.gross)
    return totals, sorted(edges)
