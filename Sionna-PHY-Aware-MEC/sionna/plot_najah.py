"""Figures of the An-Najah New Campus study: SINR map with OSM building footprints and labels."""
import json, os, numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MPoly

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out_najah"); FIG = os.path.join(HERE, "fig_najah"); os.makedirs(FIG, exist_ok=True)
meta = json.load(open(os.path.join(HERE, "najah_scene", "najah_meta.json")))
osm = json.load(open(os.path.join(HERE, "osm_najah.json")))
plt.rcParams.update({"font.size": 9, "font.family": "serif", "savefig.bbox": "tight"})
LABELS = {"المكتبة": "Library", "كلية العلوم": "Science", "كلية الهندسة": "Engineering",
          "كلية الهندسة و تكنولوجيا المعلومات": "Eng. & IT", "كلية الطب و علوم الصحة": "Medicine",
          "كلية الصيدلة": "Pharmacy", "كلية الفنون الجميلة": "Fine Arts", "المركز الكوري": "Korean Center",
          "كلية الرياضة": "Sports", "مصلى الجامعة": "Mosque", "البوابة الرئيسية": "Main gate",
          "مسرح الأمير تركي": "Theatre", "كلية الإعلام القانون": "Media & Law"}

for band, title in [("3p5GHz", "3.5 GHz"), ("28GHz", "28 GHz (+18 dB array gain)")]:
    m = np.load(f"{OUT}/maps_{band}.npz")
    c, s, aps = m["centers"], m["sinr_dl"], m["aps"]
    fig, ax = plt.subplots(figsize=(3.45, 2.55))
    ext = [c[..., 0].min(), c[..., 0].max(), c[..., 1].min(), c[..., 1].max()]
    im = ax.imshow(np.where(m["valid"], s, np.nan), origin="lower", extent=ext, cmap="viridis",
                   vmin=-10, vmax=40, interpolation="nearest")
    ax.set_facecolor("#e6e6e6")
    for b in osm["blds"]:
        ax.add_patch(MPoly(b["p"], closed=True, fc="#9a9a9a", ec="#4d4d4d", lw=.3))
    cp = np.array(osm["campus"]); ax.plot(cp[:, 0], cp[:, 1], "w--", lw=.9, label="campus boundary")
    ax.scatter(aps[:, 0], aps[:, 1], marker="^", c="red", s=16, edgecolor="k", lw=.4, label="AP / gNB", zorder=5)
    done = set()
    for b in osm["blds"]:
        n = LABELS.get(b.get("n"))
        if n and n not in done:
            done.add(n); p = np.array(b["p"]).mean(0)
            ax.text(p[0], p[1], n, fontsize=4.6, ha="center", va="center", color="white",
                    bbox=dict(fc="black", alpha=.45, lw=0, pad=.6))
    ax.set_xlim(-330, 330); ax.set_ylim(-230, 210)
    ax.set_xlabel("x [m] (east)"); ax.set_ylabel("y [m] (north)")
    ax.set_title(f"An-Najah New Campus, downlink SINR, {title}", fontsize=7.5)
    cb = fig.colorbar(im, ax=ax, fraction=.035, pad=.02); cb.set_label("SINR [dB]")
    ax.legend(loc="lower right", fontsize=5.5, framealpha=.8)
    fig.savefig(f"{FIG}/najah_sinr_{band}.pdf"); fig.savefig(f"{FIG}/najah_sinr_{band}.png", dpi=220); plt.close(fig)

# CDF comparison Munich vs An-Najah
fig, ax = plt.subplots(figsize=(3.45, 2.3))
for path, lab, ls in [(os.path.join(HERE, "out", "rate_table_3p5GHz.csv"), "Munich city centre", "-"),
                      (f"{OUT}/rate_table_3p5GHz.csv", "An-Najah campus", "--")]:
    d = np.genfromtxt(path, delimiter=",", names=True)
    for key, col, kl in [("sinr_dl_db", "C0", "DL"), ("sinr_ul_db", "C3", "UL")]:
        x = np.sort(np.clip(d[key], -40, 60)); y = np.arange(1, len(x)+1)/len(x)
        ax.plot(x, y, ls, color=col, label=f"{kl}, {lab}")
ax.axvline(-5, color="k", lw=.8, ls=":")
ax.set_xlim(-30, 50); ax.set_xlabel("SINR at 3.5 GHz [dB]"); ax.set_ylabel("CDF"); ax.grid(alpha=.3)
ax.legend(fontsize=6, loc="upper left")
fig.savefig(f"{FIG}/najah_vs_munich_cdf.pdf"); plt.close(fig)
print("ok")
