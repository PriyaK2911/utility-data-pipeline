"""
network_trace.py

Builds a connectivity graph from the cleaned data (substations = nodes,
transmission lines = edges), runs network-quality checks and a connected trace.

Run from the repo root, after etl_clean.py:

    python network_trace.py                                  # report + demo trace
    python network_trace.py --start "CEDAR VALLEY" --hops 2  # trace outward from a substation
    python network_trace.py --from "CEDAR VALLEY" --to "BRACKENRIDGE"   # path between two
    python network_trace.py --in-service-only                # ignore lines whose STATUS is not IN SERVICE

Needs: pandas, networkx   (pip install networkx)

Note: this is a connectivity trace. True upstream/downstream tracing needs a
source and a flow direction, which this public data does not contain.
"""
import argparse
import difflib
import sys
from pathlib import Path

import networkx as nx
import pandas as pd

CLEAN_DIR = Path("data/clean")
SUBS_FILE = CLEAN_DIR / "substations_clean.csv"
LINES_FILE = CLEAN_DIR / "lines_clean.csv"

report = []


def log(text=""):
    print(text)
    report.append(text)


def section(title):
    log("")
    log(f"## {title}")


# ---------------------------------------------------------------- graph
PLACEHOLDERS = {"NOT AVAILABLE"}  # an endpoint with this value means "no substation recorded"


def build_graph(subs, lines, in_service_only):
    G = nx.MultiGraph()

    for r in subs.dropna(subset=["NAME"]).to_dict("records"):
        G.add_node(r["NAME"], in_layer=True, kind=r.get("TYPE"))

    # STATUS "NOT AVAILABLE" most likely means "status not recorded", not "out of
    # service", so by default these lines stay in. Use --in-service-only to drop them.
    used = lines[lines["STATUS"] == "IN SERVICE"] if in_service_only else lines
    skipped_status = len(lines) - len(used)
    complete = used.dropna(subset=["SUB_1", "SUB_2"])
    complete = complete[~complete["SUB_1"].isin(PLACEHOLDERS) & ~complete["SUB_2"].isin(PLACEHOLDERS)]
    skipped_ends = len(used) - len(complete)

    for r in complete.to_dict("records"):
        for end in (r["SUB_1"], r["SUB_2"]):
            if end not in G:
                G.add_node(end, in_layer=False, kind=None)
        length = r.get("SHAPE__Len")
        G.add_edge(
            r["SUB_1"], r["SUB_2"],
            line_id=r["ID"],
            voltage=r.get("VOLTAGE"),
            owner=r.get("OWNER"),
            length=float(length) if pd.notna(length) else 1.0,
        )
    return G, skipped_status, skipped_ends


def find_node(G, name):
    """Return the node matching the typed name, or exit with suggestions."""
    name = name.strip().upper()
    if name in G:
        return name
    close = difflib.get_close_matches(name, list(G.nodes), n=5, cutoff=0.5)
    log(f"\nNo substation called '{name}'.")
    if close:
        log("Did you mean: " + ", ".join(close))
    sys.exit(1)


# ---------------------------------------------------------------- checks
def run_checks(G, subs):
    section("Graph summary")
    in_layer = [n for n, d in G.nodes(data=True) if d["in_layer"]]
    outside = [n for n, d in G.nodes(data=True) if not d["in_layer"]]
    log(f"- Nodes: {G.number_of_nodes()} "
        f"({len(in_layer)} from the substation layer, {len(outside)} only named by lines)")
    log(f"- Edges (lines): {G.number_of_edges()}")

    dup_names = subs["NAME"].dropna()
    dup_names = dup_names[dup_names.duplicated()].unique()
    log(f"- Substation names used more than once: {len(dup_names)}"
        + (f" ({', '.join(dup_names[:5])})" if len(dup_names) else ""))
    if len(dup_names):
        log("  Nodes are keyed by name, so duplicates are merged into one node.")

    parallel = sum(1 for u, v in set(G.edges()) if G.number_of_edges(u, v) > 1)
    log(f"- Pairs of substations joined by more than one line: {parallel}")

    section("Connected components")
    comps = sorted(nx.connected_components(G), key=len, reverse=True)
    log(f"- Components: {len(comps)}")
    log(f"- Largest component: {len(comps[0])} nodes "
        f"({len(comps[0]) / G.number_of_nodes():.0%} of the network)")
    for i, comp in enumerate(comps[1:], start=2):
        names = sorted(comp)
        shown = ", ".join(names[:6]) + (" ..." if len(names) > 6 else "")
        log(f"- Component {i}: {len(comp)} node(s): {shown}")

    isolated = sorted(n for n in in_layer if G.degree(n) == 0)
    section("Isolated substations (in the layer, no usable line)")
    log(f"- Count: {len(isolated)}")
    for n in isolated:
        log(f"  - {n}")

    section("Line endpoints not in the substation layer")
    rows = []
    for n in sorted(outside):
        # Names containing digits (UNKNOWN304304, TAP305274) are ID-based, so a
        # near match is a different substation, not a typo. Only compare real names.
        match = [] if any(ch.isdigit() for ch in n) else difflib.get_close_matches(n, in_layer, n=1, cutoff=0.8)
        score = difflib.SequenceMatcher(None, n, match[0]).ratio() if match else None
        rows.append({
            "ENDPOINT": n,
            "LINES_ATTACHED": G.degree(n),
            "POSSIBLE_SPELLING_MATCH": match[0] if match else "",
            "SIMILARITY": round(score, 2) if score else "",
        })
    out = pd.DataFrame(rows)
    log(f"- Count: {len(out)}")
    if len(out):
        out.to_csv(CLEAN_DIR / "unmatched_endpoints.csv", index=False)
        likely = out[out["POSSIBLE_SPELLING_MATCH"] != ""]
        log(f"- Possible spelling mismatches (similarity 0.8 or higher, ID-style names skipped): {len(likely)}")
        for r in likely.itertuples(index=False):
            log(f"  - {r.ENDPOINT} ~ {r.POSSIBLE_SPELLING_MATCH} ({r.SIMILARITY})")
        log("- Full list saved to data/clean/unmatched_endpoints.csv")
        log("  Names with no close match are most likely outside the Austin extract.")


# ---------------------------------------------------------------- traces
def trace_hops(G, start, hops):
    section(f"Trace: everything within {hops} hop(s) of {start}")
    dist = nx.single_source_shortest_path_length(G, start, cutoff=hops)
    log(f"- Reached {len(dist) - 1} other node(s)")
    for h in range(1, hops + 1):
        names = sorted(n for n, d in dist.items() if d == h)
        if not names:
            continue
        marked = [n if G.nodes[n]["in_layer"] else f"{n} (outside layer)" for n in names]
        log(f"- {h} hop(s): {', '.join(marked)}")


def trace_path(G, src, dst):
    section(f"Path: {src} to {dst}")
    if not nx.has_path(G, src, dst):
        log("- No connection between these two (they are in different components).")
        return
    path = nx.shortest_path(G, src, dst, weight="length")
    total = 0.0
    log(f"- Substations on the path: {len(path)}")
    for u, v in zip(path, path[1:]):
        best = min(G[u][v].values(), key=lambda d: d["length"])
        total += best["length"]
        log(f"  - {u} -> {v}  |  line {best['line_id']}, {best['voltage']} kV, {best['owner']}")
    log(f"- Total length: {total:,.0f} (units of the SHAPE__Len field; "
        "not true metres if the layer is in Web Mercator)")


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--start", help="substation name to trace outward from")
    ap.add_argument("--hops", type=int, default=2, help="how many hops outward (default 2)")
    ap.add_argument("--from", dest="src", help="path start")
    ap.add_argument("--to", dest="dst", help="path end")
    ap.add_argument("--in-service-only", action="store_true",
                    help="ignore lines whose STATUS is not IN SERVICE (default: use all lines)")
    args = ap.parse_args()

    subs = pd.read_csv(SUBS_FILE)
    lines = pd.read_csv(LINES_FILE)

    log("# Network report")
    G, skipped_status, skipped_ends = build_graph(subs, lines, args.in_service_only)
    log(f"\nLines read: {len(lines)}")
    log(f"- Left out because STATUS is not IN SERVICE (--in-service-only): {skipped_status}")
    log(f"- Left out because SUB_1 or SUB_2 is blank or 'NOT AVAILABLE': {skipped_ends}")

    run_checks(G, subs)

    if args.src and args.dst:
        trace_path(G, find_node(G, args.src), find_node(G, args.dst))
    else:
        if args.start:
            start = find_node(G, args.start)
        else:
            in_layer = [n for n, d in G.nodes(data=True) if d["in_layer"]]
            start = max(in_layer, key=G.degree)
            log(f"\n(No --start given, so the demo uses the best-connected substation: {start})")
        trace_hops(G, start, args.hops)

    (CLEAN_DIR / "network_report.md").write_text("\n".join(report), encoding="utf-8")
    print("\nSaved: data/clean/network_report.md")


if __name__ == "__main__":
    main()