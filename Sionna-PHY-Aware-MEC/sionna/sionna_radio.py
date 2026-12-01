"""
Sionna stage of the PHY-aware MEC project.

1) Sionna RT: site-specific ray tracing of an urban scene (built-in Munich OSM scene)
   with 14 small-cell access points (one per EdgeCloudSim edge datacenter / WLAN id).
2) SINR maps (DL and UL) with reuse-3 co-channel interference, at 3.5 GHz (FR1)
   and 28 GHz (FR2, with 8x8 array gain at the AP).
3) Sionna SYS: PHY abstraction + inner-loop link adaptation (BLER target 0.1)
   maps SINR -> MCS -> effective spectral efficiency SE_eff = Qm*R*(1-BLER).
4) Exports one rate table per band for EdgeCloudSim (SionnaNetworkModel).

Usage: python sionna_radio.py  (CPU works through the Dr.Jit LLVM backend)
"""
import os, json, time
import numpy as np
import mitsuba as mi
import torch
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import sionna
import sionna.rt as rt
from sionna.rt import load_scene, PlanarArray, Transmitter, RadioMapSolver, Camera
import sionna.sys as sy
from sionna.phy.nr.utils import decode_mcs_index

OUT = os.environ.get("OUT", "out")
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(7)

# ---------------------------------------------------------------- scenario
NUM_AP = 14                       # = number of edge datacenters in tutorial3
AP_HEIGHT = 12.0                  # lamp-post / facade-mounted small cell [m]
UE_HEIGHT = 1.5
SAMPLES_PER_AP = 400              # user positions per AP (EdgeCloudSim location)
MAX_CELL_RADIUS = 110.0           # [m]

# ------------------------------------------------------------ scene selection
# SCENE=munich (default, built-in OSM city centre) or SCENE=najah (An-Najah New Campus,
# built from OpenStreetMap by build_najah_scene.py)
SCENE = os.environ.get("SCENE", "munich")
_HERE = os.path.dirname(os.path.abspath(__file__))
SCENES = {
    "munich": dict(file=None, size=[900., 500.], xs=[-330, -220, -110, 0, 110, 220, 330], ys=[-110, 110],
                   radius=110.0, sky=[(-250, 0), (0, 0), (250, 0)], cam=[0, -1, 1250], area=None),
    "najah": dict(file=os.path.join(_HERE, "najah_scene", "najah.xml"), size=[760., 520.],
                  xs=[-195, -130, -65, 0, 65, 130, 195], ys=[-85, 40], radius=55.0,
                  sky=[(-200, 0), (0, 0), (200, 0)], cam=[0, -1, 1050], area="campus"),
}
CFG = SCENES[SCENE]
MAX_CELL_RADIUS = CFG["radius"]
# common rate reference: median FR1 link of the Munich study (SE_ref * 100 MHz), so that
# both scenes map to the same EdgeCloudSim throughput scale
REF_RATE_FIXED = float(os.environ.get("REF_RATE", "0")) or None


def area_mask(centers):
    """True for pixels inside the study area (An-Najah campus polygon + 25 m), else all True."""
    if CFG["area"] != "campus":
        return np.ones(centers.shape[:2], bool)
    from shapely.geometry import Polygon, Point
    camp = Polygon(json.load(open(os.path.join(_HERE, "najah_scene", "najah_meta.json")))["campus"]).buffer(25)
    return np.array([[camp.contains(Point(c[0], c[1])) for c in row] for row in centers])


def _load():
    return load_scene(CFG["file"]) if CFG["file"] else load_scene(rt.scene.munich)
CELL = 4.0                        # radio-map resolution [m]

BANDS = {
    "3p5GHz": dict(fc=3.5e9, bw=100e6, ap_dbm=30.0, ue_dbm=23.0, g_ap_db=0.0,  nf_ue=7.0, nf_ap=5.0),
    "28GHz":  dict(fc=28e9,  bw=400e6, ap_dbm=30.0, ue_dbm=23.0, g_ap_db=18.0, nf_ue=10.0, nf_ap=7.0),
}
REUSE = 3                         # frequency reuse factor among the 14 APs
UL_IOT_DB = 3.0                   # uplink interference-over-thermal margin
BLER_TARGET = 0.1
CB_SIZE = 4000                    # code block size used for BLER lookup [bits]
SINR_MIN_DB = -5.0                # below this the PHY abstraction has no valid MCS
# Calibration of the SYS abstraction against the Sionna PHY PUSCH link-level curves
# (sionna_phy_bler.py): the abstraction is 1-2 dB optimistic at low MCS, so a positive
# offset makes link adaptation conservative, e.g. SINR_OFFSET_DB=1.5 python sionna_radio.py
SINR_OFFSET_DB = float(os.environ.get("SINR_OFFSET_DB", "0"))


def outdoor_mask():
    """Pixels at UE height that are outdoors: illuminated by a 'sky' transmitter."""
    scene = _load()
    scene.frequency = 3.5e9
    scene.tx_array = PlanarArray(num_rows=1, num_cols=1, pattern="iso", polarization="V")
    scene.rx_array = scene.tx_array
    for i, (x, y) in enumerate(CFG["sky"]):
        scene.add(Transmitter(f"sky{i}", position=[x, y, 400.], power_dbm=30))
    rm = RadioMapSolver()(scene, max_depth=1, cell_size=[CELL, CELL], samples_per_tx=4*10**6,
                          center=[0., 0., UE_HEIGHT], orientation=[0., 0., 0.], size=CFG["size"])
    pg = np.array(rm.path_gain.numpy()).max(0)
    return pg > 0, np.array(rm.cell_centers.numpy())


def ap_positions():
    """14 AP targets on a 7x2 grid, snapped to the nearest open outdoor (street) pixel."""
    from scipy.ndimage import binary_erosion
    global OUTDOOR
    out, centers = outdoor_mask()
    OUTDOOR = out
    open_area = binary_erosion(out, iterations=2) & area_mask(centers)  # >= ~8 m from facades
    cand = centers[open_area][:, :2]
    xs, ys = CFG["xs"], CFG["ys"]
    pos = []
    for y in ys:
        for x in xs:
            k = np.argmin(np.linalg.norm(cand - [x, y], axis=1))
            pos.append([float(cand[k, 0]), float(cand[k, 1]), AP_HEIGHT])
    return np.array(pos[:NUM_AP])


AP_CACHE = None
REF_RATE = None
OUTDOOR = None


def compute_band(name, p):
    scene = _load()
    scene.frequency = p["fc"]
    scene.bandwidth = p["bw"]
    scene.tx_array = PlanarArray(num_rows=1, num_cols=1, pattern="iso", polarization="V")
    scene.rx_array = scene.tx_array
    global AP_CACHE
    if AP_CACHE is None:
        AP_CACHE = ap_positions()
    aps = AP_CACHE
    for i, xyz in enumerate(aps):
        scene.add(Transmitter(f"ap{i}", position=xyz.tolist(), power_dbm=p["ap_dbm"]))

    t0 = time.time()
    solver = RadioMapSolver()
    rm = solver(scene, max_depth=5, cell_size=[CELL, CELL],
                samples_per_tx=(10**6 if os.environ.get("QUICK") else 10**7), center=[0., 0., UE_HEIGHT],
                orientation=[0., 0., 0.], size=CFG["size"],
                diffraction=True)
    pg = np.array(rm.path_gain.numpy())            # [num_tx, H, W] linear
    centers = np.array(rm.cell_centers.numpy())    # [H, W, 3]
    print(f"[{name}] radio map {pg.shape} in {time.time()-t0:.1f}s")

    # top-view render of the scene with the path-gain map (thesis figure)
    try:
        cam = Camera(position=CFG["cam"], look_at=[0, 0, 0])
        scene.render_to_file(camera=cam, radio_map=rm, rm_metric="path_gain",
                             rm_db_scale=True, rm_vmin=-140, rm_vmax=-50,
                             filename=f"{OUT}/render_{name}.png",
                             resolution=[1200, 700], num_samples=64)
    except Exception as e:  # rendering is optional
        print("render failed:", e)

    # ---------------------------------------------------------- SINR maps
    g = p["g_ap_db"]
    noise_ue = -174 + 10*np.log10(p["bw"]) + p["nf_ue"]    # dBm (DL receiver)
    noise_ap = -174 + 10*np.log10(p["bw"]) + p["nf_ap"]    # dBm (UL receiver)
    chan = np.arange(NUM_AP) % REUSE
    pg_db = 10*np.log10(np.maximum(pg, 1e-30))
    valid = (pg.max(axis=0) > 0) & OUTDOOR                  # outdoor (street-level) pixels
    serv = pg.argmax(axis=0)
    rx_dl = p["ap_dbm"] + g + pg_db                          # [tx,H,W] dBm
    lin = 10**(rx_dl/10)
    S = np.take_along_axis(lin, serv[None], 0)[0]
    same = (chan[:, None, None] == chan[serv][None])
    I = (lin*same).sum(0) - S
    sinr_dl = 10*np.log10(S/(I + 10**(noise_ue/10)))
    snr_ul = p["ue_dbm"] + g + np.take_along_axis(pg_db, serv[None], 0)[0] - noise_ap - UL_IOT_DB
    sinr_dl[~valid] = np.nan
    snr_ul[~valid] = np.nan

    np.savez_compressed(f"{OUT}/maps_{name}.npz", sinr_dl=sinr_dl, sinr_ul=snr_ul,
                        serv=serv, centers=centers, aps=aps, valid=valid)

    # ---------------------------------------------------------- user drops
    AREA = area_mask(centers)
    rows = []
    for ap in range(NUM_AP):
        d = np.linalg.norm(centers[..., :2] - aps[ap, :2], axis=-1)
        m = valid & (serv == ap) & (d <= MAX_CELL_RADIUS)
        # devices of an EdgeCloudSim location may also sit in a neighbour's shadow:
        # draw from the disc around the AP (any pixel the AP covers), not only its best area
        m_disc = valid & (d <= MAX_CELL_RADIUS) & AREA
        idx = np.argwhere(m_disc)
        pick = idx[rng.choice(len(idx), SAMPLES_PER_AP, replace=len(idx) < SAMPLES_PER_AP)]
        for (h, w) in pick:
            # SINR w.r.t. THIS AP (the device is attached to the AP of its location)
            s_lin = lin[ap, h, w]
            i_lin = (lin[:, h, w]*(chan == chan[ap])).sum() - s_lin
            sdl = 10*np.log10(s_lin/(i_lin + 10**(noise_ue/10)))
            sul = p["ue_dbm"] + g + pg_db[ap, h, w] - noise_ap - UL_IOT_DB
            rows.append([ap, centers[h, w, 0], centers[h, w, 1], d[h, w], sdl, sul])
    rows = np.array(rows)
    return rows, dict(noise_ue=noise_ue, noise_ap=noise_ap)


# -------------------------------------------------------------- Sionna SYS
PHY_ABS = sy.PHYAbstraction()
ILLA = sy.InnerLoopLinkAdaptation(PHY_ABS, bler_target=BLER_TARGET)


def link_adaptation(sinr_db, category):
    """category 0 = PUSCH (uplink), 1 = PDSCH (downlink)."""
    s = torch.tensor(np.clip(sinr_db - SINR_OFFSET_DB, -30, 60), dtype=torch.float32)[None]
    s_lin = 10**(s/10)
    re = torch.full_like(s, 3000.)
    mcs = ILLA(sinr_eff=s_lin, num_allocated_re=re, mcs_table_index=1, mcs_category=category)
    mcs = torch.clamp(mcs, min=3)  # Sionna tables start at MCS 3 (table 1)
    bler = PHY_ABS.get_bler(mcs_index=mcs, mcs_table_index=1, mcs_category=category,
                            cb_size=CB_SIZE, snr_eff=s_lin)
    qm, r = decode_mcs_index(mcs, table_index=1, is_pusch=(category == 0))
    se = (qm*r).float()
    mcs, bler, se = mcs[0].numpy(), bler[0].numpy(), se[0].numpy()
    outage = (bler > 0.5) | (sinr_db < SINR_MIN_DB)
    se_eff = np.where(outage, 0.0, se*(1-bler))
    return mcs, bler, se, se_eff, outage


def main():
    summary = {}
    curves = {}
    for name, p in BANDS.items():
        rows, info = compute_band(name, p)
        mcs_dl, bler_dl, se_dl, sedl, out_dl = link_adaptation(rows[:, 4], 1)
        mcs_ul, bler_ul, se_ul, seul, out_ul = link_adaptation(rows[:, 5], 0)
        outage = out_dl | out_ul
        # reference = median FR1 link rate (SE_ref * B_FR1): the empirical EdgeCloudSim WLAN
        # throughput table is mapped to the median FR1 user; FR2 keeps its 4x bandwidth.
        se_ref = float(np.median(np.minimum(sedl, seul)[~outage]))
        global REF_RATE
        if REF_RATE is None:
            REF_RATE = REF_RATE_FIXED or se_ref*p["bw"]
        fac_ul = np.where(outage, 0.0, seul*p["bw"]/REF_RATE)
        fac_dl = np.where(outage, 0.0, sedl*p["bw"]/REF_RATE)
        hdr = "ap_id,x,y,dist_m,sinr_dl_db,sinr_ul_db,mcs_dl,mcs_ul,bler_dl,bler_ul,se_dl,se_ul,rate_factor_dl,rate_factor_ul,outage"
        tab = np.column_stack([rows, mcs_dl, mcs_ul, bler_dl, bler_ul, sedl, seul, fac_dl, fac_ul, outage.astype(int)])
        fmt = ["%d", "%.1f", "%.1f", "%.1f", "%.2f", "%.2f", "%d", "%d", "%.4f", "%.4f", "%.4f", "%.4f", "%.4f", "%.4f", "%d"]
        np.savetxt(f"{OUT}/rate_table_{name}.csv", tab, delimiter=",", header=hdr, comments="", fmt=fmt)
        summary[name] = dict(se_ref=se_ref, outage_pct=float(100*outage.mean()),
                             median_sinr_dl=float(np.median(rows[:, 4])),
                             median_sinr_ul=float(np.median(rows[:, 5])),
                             mean_rate_dl_mbps=float(np.mean(sedl)*p["bw"]/1e6),
                             mean_rate_ul_mbps=float(np.mean(seul)*p["bw"]/1e6),
                             **info)
        print(name, summary[name])
    with open(f"{OUT}/radio_summary.json", "w") as f:
        json.dump(summary, f, indent=2)

    # SINR -> SE curve of the PHY abstraction (link-adaptation staircase)
    grid = np.linspace(-10, 30, 401)
    for cat, lab in [(0, "PUSCH (UL)"), (1, "PDSCH (DL)")]:
        m, b, se, see, o = link_adaptation(grid, cat)
        curves[lab] = (grid, see, m)
    np.save(f"{OUT}/la_curves.npy", np.array([curves[k][1] for k in curves]))
    np.save(f"{OUT}/la_grid.npy", grid)


if __name__ == "__main__":
    print("Sionna", sionna.__version__)
    main()
