"""
spatial_check.py

Uses the GeoJSON geometry (not just names) to check the network:
  - snaps each line end to the nearest substation
  - compares what the geometry touches with the SUB_1 / SUB_2 attributes
  - tells apart substations that share a name (e.g. MARSHALL FORD)
  - rebuilds the connectivity graph from the snapped ends
  - writes an interactive map you can open in any browser

Run from the repo root:

    python spatial_check.py
    python spatial_check.py --tolerance 500     # snap distance in metres (default 300)

Reads:   data/raw/Substations.geojson, data/raw/ElectricPower_Trans.geojson
Writes:  data/clean/spatial_report.md, line_endpoint_snaps.csv, network_map.html
Needs:   pandas, networkx. The map needs internet when you open it (Leaflet and
         OpenStreetMap tiles load from the web).

The GeoJSON must be in longitude/latitude (WGS84). The GeoJSON export option in
ArcGIS Pro writes it that way.
"""
import argparse
import json
import math
import sys
from pathlib import Path

import networkx as nx
import pandas as pd

RAW_DIR = Path("data/raw")
CLEAN_DIR = Path("data/clean")
SUBS_FILE = RAW_DIR / "Substations.geojson"
LINES_FILE = RAW_DIR / "ElectricPower_Trans.geojson"

report = []


def log(text=""):
    print(text)
    report.append(text)


def section(title):
    log("")
    log(f"## {title}")


# ---------------------------------------------------------------- reading
def get(props, key):
    """Case-insensitive property lookup."""
    for k, v in (props or {}).items():
        if k.upper() == key:
            return v
    return None


def norm(v):
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return None
    s = " ".join(str(v).split()).upper()
    return s or None


def load_features(path):
    if not path.exists():
        sys.exit(f"File not found: {path}")
    with open(path, encoding="utf-8") as f:
        return json.load(f).get("features", [])


def load_subs(path):
    subs, skipped = [], 0
    for i, ft in enumerate(load_features(path)):
        g = ft.get("geometry") or {}
        if g.get("type") != "Point" or not g.get("coordinates"):
            skipped += 1
            continue
        lon, lat = g["coordinates"][:2]
        p = ft.get("properties") or {}
        subs.append({"idx": i, "id": get(p, "ID"), "name": norm(get(p, "NAME")),
                     "kind": get(p, "TYPE"), "lon": lon, "lat": lat})
    return subs, skipped


def load_lines(path):
    lines, skipped, seen, dropped = [], 0, set(), 0
    for i, ft in enumerate(load_features(path)):
        g = ft.get("geometry") or {}
        t, c = g.get("type"), g.get("coordinates")
        if t == "LineString" and c:
            parts = [c]
        elif t == "MultiLineString" and c:
            parts = [p for p in c if p]
        else:
            parts = []
        if not parts:
            skipped += 1
            continue
        p = ft.get("properties") or {}
        start, end = parts[0][0][:2], parts[-1][-1][:2]
        line = {"id": get(p, "ID"), "sub1": norm(get(p, "SUB_1")), "sub2": norm(get(p, "SUB_2")),
                "status": norm(get(p, "STATUS")), "voltage": get(p, "VOLTAGE"),
                "start": start, "end": end, "parts": parts}
        key = (line["id"], line["sub1"], line["sub2"], tuple(start), tuple(end))
        if key in seen:  # the ETL also removes exact duplicate rows
            dropped += 1
            continue
        seen.add(key)
        lines.append(line)
    return lines, skipped, dropped


def check_wgs84(subs, lines):
    xs = [s["lon"] for s in subs] + [ln["start"][0] for ln in lines]
    ys = [s["lat"] for s in subs] + [ln["start"][1] for ln in lines]
    if any(abs(x) > 180 for x in xs) or any(abs(y) > 90 for y in ys):
        sys.exit("The coordinates are not longitude/latitude. Export the GeoJSON again from "
                 "ArcGIS Pro with the GeoJSON output option, which writes WGS84.")


# ---------------------------------------------------------------- geometry
def dist_m(a, b):
    lat = math.radians((a[1] + b[1]) / 2)
    dx = math.radians(b[0] - a[0]) * math.cos(lat) * 6371000
    dy = math.radians(b[1] - a[1]) * 6371000
    return math.hypot(dx, dy)


def nearest(pt, subs):
    best, best_d = None, float("inf")
    for s in subs:
        d = dist_m(pt, (s["lon"], s["lat"]))
        if d < best_d:
            best, best_d = s, d
    return best, best_d


# ---------------------------------------------------------------- map
MAP_TEMPLATE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Austin transmission network check</title>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css">
<style>
html, body, #map { height: 100%; margin: 0; }
.legend { background: #fff; padding: 8px 10px; font: 13px/1.5 system-ui, sans-serif;
          border-radius: 6px; box-shadow: 0 1px 4px rgba(0,0,0,.3); color: #222; }
.legend i { display: inline-block; width: 18px; height: 4px; margin-right: 6px; vertical-align: middle; }
.legend b { display: inline-block; width: 10px; height: 10px; border-radius: 50%; margin-right: 8px; vertical-align: middle; }
</style></head>
<body><div id="map"></div>
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<script>
const DATA = __DATA__;
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const map = L.map("map");
L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png",
  {maxZoom: 18, attribution: "&copy; OpenStreetMap contributors"}).addTo(map);
const LINE_COLOR = {OK: "#2a6fdb", ONE_END_OUTSIDE: "#7a8aa0", NAME_MISMATCH: "#d62728",
                    NO_SUBSTATION_NEARBY: "#ff7f0e", BOTH_ENDS_SAME_SUBSTATION: "#9467bd"};
const all = [];
DATA.lines.forEach(l => {
  const pl = L.polyline(l.parts, {color: LINE_COLOR[l.check] || "#2a6fdb", weight: 2.5, opacity: .85,
                                  dashArray: l.status === "NOT AVAILABLE" ? "6 5" : null}).addTo(map);
  pl.bindPopup(`<b>Line ${esc(l.id)}</b><br>${esc(l.sub1)} to ${esc(l.sub2)}<br>` +
               `${esc(l.voltage)} kV, status: ${esc(l.status)}<br>Check: ${esc(l.check)}`);
  l.parts.forEach(p => p.forEach(c => all.push(c)));
});
DATA.subs.forEach(s => {
  const color = s.isolated ? "#d62728" : (s.dup ? "#ff7f0e" : "#0b2545");
  L.circleMarker([s.lat, s.lon], {radius: 5, color: "#fff", weight: 1, fillColor: color, fillOpacity: 1})
    .addTo(map).bindPopup(`<b>${esc(s.name)}</b><br>ID ${esc(s.id)}, ${esc(s.kind)}<br>` +
                          `Lines snapped here: ${s.degree}` + (s.isolated ? "<br>Isolated" : "") +
                          (s.dup ? "<br>Name used by more than one substation" : ""));
  all.push([s.lat, s.lon]);
});
if (all.length) map.fitBounds(all);
const legend = L.control({position: "bottomleft"});
legend.onAdd = () => {
  const d = L.DomUtil.create("div", "legend");
  d.innerHTML = '<i style="background:#2a6fdb"></i>Line matches substations<br>' +
    '<i style="background:#7a8aa0"></i>One end leaves the extract<br>' +
    '<i style="background:#d62728"></i>Names and geometry disagree<br>' +
    '<i style="background:#ff7f0e"></i>No substation near either end<br>' +
    '<i style="background:#fff;border-top:2px dashed #555;height:0"></i>Dashed: status NOT AVAILABLE<br>' +
    '<b style="background:#0b2545"></b>Substation<br><b style="background:#d62728"></b>Isolated substation<br>' +
    '<b style="background:#ff7f0e"></b>Shared name';
  return d;
};
legend.addTo(map);
</script></body></html>
"""


def write_map(path, subs, lines, rows, isolated, dup_names, degree):
    data = {
        "subs": [{"name": s["name"], "id": s["id"], "kind": s["kind"], "lat": s["lat"], "lon": s["lon"],
                  "isolated": s["idx"] in isolated, "dup": s["name"] in dup_names,
                  "degree": degree.get(s["idx"], 0)} for s in subs],
        "lines": [{"id": ln["id"], "sub1": ln["sub1"], "sub2": ln["sub2"], "status": ln["status"],
                   "voltage": ln["voltage"], "check": r["CHECK"],
                   "parts": [[[c[1], c[0]] for c in part] for part in ln["parts"]]}
                  for ln, r in zip(lines, rows)],
    }
    blob = json.dumps(data, default=str).replace("</", "<\\/")
    path.write_text(MAP_TEMPLATE.replace("__DATA__", blob), encoding="utf-8")


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--tolerance", type=float, default=300.0,
                    help="max distance in metres between a line end and a substation (default 300)")
    args = ap.parse_args()
    tol = args.tolerance

    subs, skipped_s = load_subs(SUBS_FILE)
    lines, skipped_l, dropped = load_lines(LINES_FILE)
    check_wgs84(subs, lines)
    CLEAN_DIR.mkdir(parents=True, exist_ok=True)

    log("# Spatial check")
    log(f"\nSubstations read: {len(subs)} (skipped, not points: {skipped_s})")
    log(f"Lines read: {len(lines)} (skipped, no line geometry: {skipped_l}; exact duplicates dropped: {dropped})")
    log(f"Snap tolerance: {tol:.0f} m")
    log("Each line end is matched to the nearest substation. For lines made of several parts, "
        "the start of the first part and the end of the last part are used.")

    # ---- snap every line end
    G = nx.Graph()
    for s in subs:
        G.add_node(s["idx"], name=s["name"])
    rows, all_dists = [], []
    for ln in lines:
        ends = []
        for pt in (ln["start"], ln["end"]):
            s, d = nearest(pt, subs)
            ends.append((s, d, d <= tol))
            all_dists.append(d)
        snapped = [e[0] for e in ends if e[2]]
        snapped_names = {s["name"] for s in snapped}
        attr = {n for n in (ln["sub1"], ln["sub2"]) if n}

        if len(snapped) == 2:
            if snapped[0]["idx"] == snapped[1]["idx"]:
                check = "BOTH_ENDS_SAME_SUBSTATION"
            else:
                check = "OK" if snapped_names == attr else "NAME_MISMATCH"
        elif len(snapped) == 1:
            check = "ONE_END_OUTSIDE" if snapped_names <= attr else "NAME_MISMATCH"
        else:
            check = "NO_SUBSTATION_NEARBY"

        keys = []
        for s, d, ok in ends:
            if ok:
                keys.append(s["idx"])
            else:
                left = attr - snapped_names
                keys.append("EXT:" + next(iter(left)) if len(snapped) == 1 and len(left) == 1 else None)
        if keys[0] is not None and keys[1] is not None and keys[0] != keys[1]:
            for k in keys:
                if isinstance(k, str):
                    G.add_node(k, name=k[4:])
            G.add_edge(keys[0], keys[1])

        rows.append({
            "LINE_ID": ln["id"], "STATUS": ln["status"], "SUB_1": ln["sub1"], "SUB_2": ln["sub2"],
            "START_SUBSTATION": ends[0][0]["name"] if ends[0][2] else "",
            "START_SUBSTATION_ID": ends[0][0]["id"] if ends[0][2] else "",
            "START_DIST_M": round(ends[0][1]), "START_NEAREST": ends[0][0]["name"],
            "END_SUBSTATION": ends[1][0]["name"] if ends[1][2] else "",
            "END_SUBSTATION_ID": ends[1][0]["id"] if ends[1][2] else "",
            "END_DIST_M": round(ends[1][1]), "END_NEAREST": ends[1][0]["name"],
            "CHECK": check,
        })

    df = pd.DataFrame(rows)
    df.to_csv(CLEAN_DIR / "line_endpoint_snaps.csv", index=False)

    section("Snap distances (nearest substation to each line end)")
    dist = pd.Series(all_dists)
    near_miss = int(((dist > tol) & (dist <= tol * 3)).sum())
    log(f"- Line ends within tolerance: {int((dist <= tol).sum())} of {len(dist)} "
        f"(median distance {dist.median():.0f} m)")
    log(f"- Ends just outside tolerance ({tol:.0f} to {tol * 3:.0f} m): {near_miss}. "
        "If this number is large, try a bigger --tolerance.")

    section("Line check results")
    for name, n in df["CHECK"].value_counts().items():
        log(f"- {name}: {n}")
    log("- OK: both ends touch substations whose names match SUB_1 and SUB_2")
    log("- ONE_END_OUTSIDE: one end touches the matching substation, the other leaves the extract")
    log("- NAME_MISMATCH: the geometry touches a different substation than SUB_1 / SUB_2 say")
    log("- NO_SUBSTATION_NEARBY: neither end is near any substation in the layer")
    bad = df[df["CHECK"].isin(["NAME_MISMATCH", "NO_SUBSTATION_NEARBY", "BOTH_ENDS_SAME_SUBSTATION"])]
    if len(bad):
        log("")
        log("Lines to review (first 15):")
        for r in bad.head(15).itertuples(index=False):
            log(f"  - line {r.LINE_ID} [{r.CHECK}]: attributes say {r.SUB_1} / {r.SUB_2}, "
                f"geometry touches {r.START_SUBSTATION or '(none)'} / {r.END_SUBSTATION or '(none)'}")
        log("  Full list: data/clean/line_endpoint_snaps.csv")

    section("Substations that share a name")
    by_name = {}
    for s in subs:
        by_name.setdefault(s["name"], []).append(s)
    dups = {n: v for n, v in by_name.items() if n and len(v) > 1}
    log(f"- Names used more than once: {len(dups)}")
    for n, group in dups.items():
        for s in group:
            log(f"  - {n}: ID {s['id']} at ({s['lat']:.4f}, {s['lon']:.4f}), "
                f"lines snapped here: {G.degree(s['idx'])}")
    if dups:
        log("  Use the ID, not the name, to tell these apart.")

    section("Connectivity from the snapped geometry")
    comps = sorted(nx.connected_components(G), key=len, reverse=True)
    isolated = {s["idx"] for s in subs if G.degree(s["idx"]) == 0}
    log(f"- Nodes: {G.number_of_nodes()}, edges: {G.number_of_edges()}")
    log(f"- Components: {len(comps)}; largest has {len(comps[0])} nodes "
        f"({len(comps[0]) / G.number_of_nodes():.0%})")
    log(f"- Isolated substations: {len(isolated)}")
    log("- Compare these numbers with data/clean/network_report.md (the name-based version).")

    if isolated:
        section("Isolated substations: closest line end")
        ends_all = [(ln["id"], pt) for ln in lines for pt in (ln["start"], ln["end"])]
        for s in sorted((x for x in subs if x["idx"] in isolated), key=lambda x: x["name"] or ""):
            lid, d = min(((i, dist_m((s["lon"], s["lat"]), pt)) for i, pt in ends_all), key=lambda t: t[1])
            log(f"- {s['name']} (ID {s['id']}): closest line end is line {lid}, {d:,.0f} m away")
        log("  A small distance suggests the tolerance is too tight. A large one suggests a real data gap.")

    degree = {s["idx"]: G.degree(s["idx"]) for s in subs}
    write_map(CLEAN_DIR / "network_map.html", subs, lines, rows, isolated, set(dups), degree)
    (CLEAN_DIR / "spatial_report.md").write_text("\n".join(report), encoding="utf-8")
    print("\nSaved: data/clean/spatial_report.md, line_endpoint_snaps.csv, network_map.html")


if __name__ == "__main__":
    main()