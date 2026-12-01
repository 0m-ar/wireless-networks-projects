import json, os, numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = os.environ.get("OUT", "out"); FIG = os.environ.get("FIG", "fig"); os.makedirs(FIG, exist_ok=True)
plt.rcParams.update({"font.size": 9, "font.family": "serif", "axes.grid": True, "grid.alpha": .3,
                     "figure.dpi": 150, "savefig.bbox": "tight"})
W = 3.45

# 1) SINR maps
for band, title in [("3p5GHz", "3.5 GHz (FR1, n78)"), ("28GHz", "28 GHz (FR2, n257, 18 dB array gain)")]:
    if not os.path.exists(f"{OUT}/maps_{band}.npz"): continue
    m = np.load(f"{OUT}/maps_{band}.npz")
    c, s, aps = m["centers"], m["sinr_dl"], m["aps"]
    fig, ax = plt.subplots(figsize=(W, 2.2))
    ext = [c[..., 0].min(), c[..., 0].max(), c[..., 1].min(), c[..., 1].max()]
    im = ax.imshow(np.where(m["valid"], s, np.nan), origin="lower", extent=ext, cmap="viridis",
                   vmin=-10, vmax=40, interpolation="nearest")
    ax.set_facecolor("#d9d9d9")
    ax.scatter(aps[:, 0], aps[:, 1], marker="^", c="red", s=18, edgecolor="k", lw=.4, label="AP / gNB")
    for i, a in enumerate(aps):
        ax.text(a[0]+6, a[1]+6, str(i), fontsize=6, color="white")
    ax.set_xlabel("x [m]"); ax.set_ylabel("y [m]"); ax.grid(False)
    ax.set_title(f"Downlink SINR, {title}", fontsize=8)
    cb = fig.colorbar(im, ax=ax, fraction=.035, pad=.02); cb.set_label("SINR [dB]")
    ax.legend(loc="lower right", fontsize=6, framealpha=.8)
    fig.savefig(f"{FIG}/sinr_map_{band}.pdf"); plt.close(fig)

# 2) SINR CDF of the dropped EdgeCloudSim users
fig, ax = plt.subplots(figsize=(W, 2.3))
for band, ls, lab in [("3p5GHz", "-", "3.5 GHz"), ("28GHz", "--", "28 GHz")]:
    d = np.genfromtxt(f"{OUT}/rate_table_{band}.csv", delimiter=",", names=True)
    for key, col, kl in [("sinr_dl_db", "C0", "DL"), ("sinr_ul_db", "C3", "UL")]:
        x = np.sort(np.clip(d[key], -40, 60)); y = np.arange(1, len(x)+1)/len(x)
        ax.plot(x, y, ls, color=col, label=f"{kl}, {lab}")
ax.axvline(-5, color="k", lw=.8, ls=":"); ax.text(-4.3, .03, "outage\nthreshold", fontsize=6)
ax.set_xlim(-30, 50); ax.set_xlabel("SINR [dB]"); ax.set_ylabel("CDF"); ax.legend(fontsize=6.5, loc="upper left")
fig.savefig(f"{FIG}/sinr_cdf.pdf"); plt.close(fig)

# 3) Link adaptation: SE_eff vs SINR (Sionna SYS) vs Shannon
g = np.load(f"{OUT}/la_grid.npy"); cur = np.load(f"{OUT}/la_curves.npy")
fig, ax = plt.subplots(figsize=(W, 2.2))
ax.plot(g, np.log2(1+10**(g/10)), "k--", lw=1, label="Shannon $\\log_2(1+\\gamma)$")
ax.plot(g, cur[0], color="C3", label="Sionna SYS, PUSCH (UL)")
ax.plot(g, cur[1], color="C0", label="Sionna SYS, PDSCH (DL)")
ax.set_xlabel("SINR $\\gamma$ [dB]"); ax.set_ylabel("$SE_{\\rm eff}$ [bit/s/Hz]")
ax.set_xlim(-10, 30); ax.legend(fontsize=6.5)
fig.savefig(f"{FIG}/la_curve.pdf"); plt.close(fig)

# 4) Rate vs distance (FR1): ray tracing vs 3GPP UMi model
d = np.genfromtxt(f"{OUT}/rate_table_3p5GHz.csv", delimiter=",", names=True)
fig, ax = plt.subplots(figsize=(W, 2.3))
B = 100e6
RMAX = float(d["dist_m"].max())
ok = d["outage"] == 0
ax.scatter(d["dist_m"][ok], d["se_dl"][ok]*B/1e6, s=3, alpha=.35, label="Sionna RT + SYS (DL)")
ax.scatter(d["dist_m"][~ok], np.zeros((~ok).sum()), s=5, c="red", marker="x", label="radio outage")
dist = np.linspace(10, RMAX, 100); fc = 3.5
d3 = np.sqrt(dist**2 + (12-1.5)**2)
pl_los = 32.4 + 21*np.log10(d3) + 20*np.log10(fc)
pl_nlos = np.maximum(pl_los, 35.3*np.log10(d3) + 22.4 + 21.3*np.log10(fc) - 0.3*(1.5-1))
N = -174 + 10*np.log10(B) + 7
for pl, lab, ls in [(pl_los, "Shannon, UMi LOS", "--"), (pl_nlos, "Shannon, UMi NLOS", ":")]:
    snr = 30 - pl - N
    ax.plot(dist, B*np.log2(1+10**(snr/10))/1e6, "k"+ls, lw=1, label=lab)
ax.set_xlabel("AP-user distance [m]"); ax.set_ylabel("DL rate [Mbit/s]")
ax.legend(fontsize=6, loc="upper right"); ax.set_ylim(-30, 1300)
fig.savefig(f"{FIG}/rate_vs_distance.pdf"); plt.close(fig)

# 5) PUSCH link-level BLER
if os.path.exists(f"{OUT}/pusch_bler.json"):
    r = json.load(open(f"{OUT}/pusch_bler.json"))
    fig, ax = plt.subplots(figsize=(W, 2.3))
    for i, (mcs, v) in enumerate(sorted(r.items(), key=lambda t: int(t[0]))):
        q = {2: "QPSK", 4: "16QAM", 6: "64QAM", 8: "256QAM"}[v["qm"]]
        b = np.maximum(np.array(v["bler"]), 1e-3)
        ax.semilogy(v["snr"], b, "o-", ms=3, color=f"C{i}", label=f"MCS {mcs} ({q}, R={v['rate']:.2f})")
        ax.semilogy(v["abs_snr"], np.maximum(v["abs_bler"], 1e-3), "--", lw=.8, color=f"C{i}")
    ax.set_ylim(1e-2, 1.05); ax.set_xlabel("SNR [dB]"); ax.set_ylabel("TB BLER")
    ax.axhline(.1, color="k", lw=.6, ls=":")
    ax.legend(fontsize=6, loc="lower left")
    ax.set_title("solid: Sionna PHY PUSCH link level; dashed: SYS abstraction", fontsize=7)
    fig.savefig(f"{FIG}/pusch_bler.pdf"); plt.close(fig)
print(json.load(open(f"{OUT}/radio_summary.json")))
