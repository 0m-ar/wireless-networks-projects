"""
Sensitivity check: replace "no ray-traced path" samples with a 3GPP fallback.

Positions whose path gain to the serving AP is zero (see check_rate_tables.py) get the
3GPP TR 38.901 UMi-Street-Canyon NLOS path loss instead. Everything else is taken from
the original Sionna table, so the check needs no GPU and no new ray tracing:

  * serving path gain of valid samples is recovered from the UL SNR column
    (sinr_ul = P_ue + G + PG - N_ap - IoT, exactly as in sionna_radio.py);
  * DL interference at a repaired position = interference of the nearest valid sample
    of the same AP (same reuse-3 channel);
  * SINR -> SE_eff, BLER: the table's own Sionna SYS mapping (step function of the
    valid samples, i.e. the inner-loop link adaptation already computed by Sionna SYS);
  * rate factor = SE_eff * bw / REF_RATE, the same constant ratio as in the table.

If PHY_AWARE keeps its advantage with the repaired tables, the gain does not depend on
ray-tracing holes. Usage:
    python repair_nopath.py ../edgecloudsim/sionna/rate_table_3p5GHz.csv 3p5GHz
writes rate_table_3p5GHz_nopathfix.csv next to the input.
"""
import csv, math, os, sys
import numpy as np

BANDS = {  # must match sionna_radio.py
    "3p5GHz": dict(fc=3.5e9, bw=100e6, ap_dbm=30.0, ue_dbm=23.0, g_ap_db=0.0, nf_ue=7.0, nf_ap=5.0),
    "28GHz": dict(fc=28e9, bw=400e6, ap_dbm=30.0, ue_dbm=23.0, g_ap_db=18.0, nf_ue=10.0, nf_ap=7.0),
}
AP_H, UE_H, UL_IOT_DB, SINR_MIN_DB, NO_PATH_DB = 12.0, 1.5, 3.0, -5.0, -100.0


def umi_nlos_pl_db(d2d, fc_hz):
    """3GPP TR 38.901 Table 7.4.1-1, UMi-Street Canyon, NLOS (max with LOS, below breakpoint)."""
    fc = fc_hz / 1e9
    d3d = math.hypot(max(d2d, 10.0), AP_H - UE_H)
    los = 32.4 + 21 * math.log10(d3d) + 20 * math.log10(fc)
    nlos = 35.3 * math.log10(d3d) + 22.4 + 21.3 * math.log10(fc) - 0.3 * (UE_H - 1.5)
    return max(los, nlos)


def main(src, band):
    p = BANDS[band]
    n_ue = -174 + 10 * math.log10(p["bw"]) + p["nf_ue"]
    n_ap = -174 + 10 * math.log10(p["bw"]) + p["nf_ap"]
    g = p["g_ap_db"]
    rows = list(csv.DictReader(open(src)))
    hdr = list(rows[0].keys())
    f = lambda r, k: float(r[k])
    valid = [r for r in rows if r["outage"].strip() == "0"]
    ratio = np.median([f(r, "rate_factor_dl") / f(r, "se_dl") for r in valid if f(r, "se_dl") > 0])

    def sys_map(kind):
        """Sionna SYS link adaptation of this table, as a monotone step function."""
        pts = sorted((f(r, f"sinr_{kind}_db"), f(r, f"se_{kind}"), f(r, f"bler_{kind}"), int(r[f"mcs_{kind}"])) for r in valid)
        s = np.array([q[0] for q in pts]); se = np.maximum.accumulate([q[1] for q in pts])
        def m(x):
            i = np.searchsorted(s, x, side="right") - 1
            if x < SINR_MIN_DB or i < 0:
                return None
            j = int(np.argmin(np.abs(s - x)))
            return float(se[i]), pts[j][2], pts[j][3]
        return m

    map_dl, map_ul = sys_map("dl"), sys_map("ul")
    # interference + noise of valid samples, from the recovered serving path gain
    inr = {}
    for r in valid:
        pg = f(r, "sinr_ul_db") - (p["ue_dbm"] + g - n_ap - UL_IOT_DB)
        s_dbm = p["ap_dbm"] + g + pg
        inr.setdefault(r["ap_id"], []).append((f(r, "x"), f(r, "y"), s_dbm - f(r, "sinr_dl_db")))
    fixed = 0
    for r in rows:
        if f(r, "sinr_dl_db") >= NO_PATH_DB:
            continue
        pg = -umi_nlos_pl_db(f(r, "dist_m"), p["fc"])
        cand = inr.get(r["ap_id"]) or [(0, 0, n_ue)]
        x, y = f(r, "x"), f(r, "y")
        in_dbm = min(cand, key=lambda c: (c[0] - x) ** 2 + (c[1] - y) ** 2)[2]
        in_dbm = max(in_dbm, n_ue)
        sdl = p["ap_dbm"] + g + pg - in_dbm
        sul = p["ue_dbm"] + g + pg - n_ap - UL_IOT_DB
        a, b = map_dl(sdl), map_ul(sul)
        r["sinr_dl_db"], r["sinr_ul_db"] = f"{sdl:.2f}", f"{sul:.2f}"
        if a is None or b is None or a[0] <= 0 or b[0] <= 0:
            r["outage"] = "1"
            continue
        r.update(mcs_dl=a[2], mcs_ul=b[2], bler_dl=f"{a[1]:.4f}", bler_ul=f"{b[1]:.4f}",
                 se_dl=f"{a[0]:.4f}", se_ul=f"{b[0]:.4f}",
                 rate_factor_dl=f"{a[0] * ratio:.4f}", rate_factor_ul=f"{b[0] * ratio:.4f}", outage="0")
        fixed += 1
    dst = src.replace(".csv", "_nopathfix.csv")
    with open(dst, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=hdr); w.writeheader(); w.writerows(rows)
    out = sum(r["outage"].strip() == "1" for r in rows)
    print(f"{os.path.basename(dst)}: {fixed} no-path samples now have a usable link; outage {100*out/len(rows):.2f}%")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
