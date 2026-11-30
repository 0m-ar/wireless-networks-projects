"""
Diagnostics for the Sionna rate tables used by EdgeCloudSim.

For every rate table it reports how many user positions are in radio outage and
how many of those have NO ray-traced path at all to their serving AP
(path gain = 0, stored as SINR around -180 dB). Such positions are not "weak links":
the ray tracer simply found no path, which can come from deep shadowing, an AP
placed inside a building footprint, or too few rays / interactions.
Because outage drives the PHY_AWARE gain, this share should be reported.

Usage:  python check_rate_tables.py [table.csv ...]
        (default: ../edgecloudsim/sionna/rate_table_*.csv)
Writes: ../results/data/rate_table_diagnostics.json
"""
import csv, glob, json, os, statistics, sys

HERE = os.path.dirname(os.path.abspath(__file__))
NO_PATH_DB = -100.0          # any SINR below this means "path gain = 0"


def diagnose(path):
    rows = list(csv.DictReader(open(path)))
    out = [r for r in rows if r["outage"].strip() == "1"]
    nop = [r for r in out if float(r["sinr_dl_db"]) < NO_PATH_DB]
    d = sorted(float(r["dist_m"]) for r in nop)
    per_ap = {}
    for r in nop:
        per_ap[r["ap_id"]] = per_ap.get(r["ap_id"], 0) + 1
    return dict(
        table=os.path.basename(path), positions=len(rows),
        outage=len(out), outage_pct=round(100 * len(out) / len(rows), 2),
        no_path=len(nop), no_path_share_of_outage_pct=round(100 * len(nop) / max(1, len(out)), 1),
        no_path_dist_min_m=round(d[0], 1) if d else None,
        no_path_dist_median_m=round(statistics.median(d), 1) if d else None,
        no_path_per_ap=dict(sorted(per_ap.items(), key=lambda kv: int(kv[0]))),
    )


def main():
    files = sys.argv[1:] or sorted(f for f in glob.glob(os.path.join(HERE, "..", "edgecloudsim", "sionna", "rate_table_*.csv"))
                                   if "_nopathfix" not in f)
    res = [diagnose(f) for f in files]
    print(f"{'table':38s} {'outage %':>9s} {'no-path / outage':>17s} {'median dist':>12s} {'min dist':>9s}")
    for r in res:
        print(f"{r['table']:38s} {r['outage_pct']:9.2f} {r['no_path']:6d}/{r['outage']:<5d} ({r['no_path_share_of_outage_pct']:4.1f}%)"
              f" {str(r['no_path_dist_median_m']):>9s} m {str(r['no_path_dist_min_m']):>7s} m")
    if sys.argv[1:]:          # custom tables: print only
        return
    dst = os.path.join(HERE, "..", "results", "data", "rate_table_diagnostics.json")
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    json.dump(res, open(dst, "w"), indent=1)
    print("written", os.path.relpath(dst))


if __name__ == "__main__":
    main()
