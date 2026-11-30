import re, glob, json, os, numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

RUNS = os.environ.get("RUNS", "runs"); FIG = "fig"; os.makedirs(FIG, exist_ok=True)
plt.rcParams.update({"font.size": 9, "font.family": "serif", "axes.grid": True, "grid.alpha": .3,
                     "savefig.bbox": "tight"})
W = 3.45
num = r"([-\d.]+)"

rows = []
for f in sorted(glob.glob(f"{RUNS}/log_*.txt")):
    txt = open(f).read()
    for blk in txt.split("Scenario started at")[1:]:
        m = re.search(r"Scenario: (\S+) - Policy: (\S+) - #iteration: (\d+)", blk)
        n = re.search(r"#devices: (\d+)", blk)
        if not m or "percentage of failed tasks" not in blk:
            continue
        r = dict(scen=m.group(1), pol=m.group(2), ite=int(m.group(3)), dev=int(n.group(1)))
        t = re.search(r"# of tasks \(Edge/Cloud/Mobile\): (\d+)\((\d+)/(\d+)/(\d+)\)", blk)
        r.update(tasks=int(t.group(1)), tasks_edge=int(t.group(2)), tasks_cloud=int(t.group(3)))
        fl = re.search(r"# of failed tasks \(Edge/Cloud/Mobile\): (\d+)\((\d+)/(\d+)/(\d+)\)", blk)
        r.update(failed=int(fl.group(1)), failed_edge=int(fl.group(2)), failed_cloud=int(fl.group(3)))
        v = re.search(r"due to vm capacity \(Edge/Cloud/Mobile\): (\d+)\((\d+)/(\d+)", blk)
        r.update(fail_vm=int(v.group(1)))
        nw = re.search(r"Network\(WLAN/MAN/WAN/GSM\): (\d+)/(\d+)/(\d+)\((\d+)/(\d+)/(\d+)/(\d+)\)", blk)
        r.update(fail_mob=int(nw.group(1)), fail_net=int(nw.group(3)), fail_wlan=int(nw.group(4)),
                 fail_man=int(nw.group(5)), fail_wan=int(nw.group(6)))
        r["fail_pct"] = float(re.search(r"percentage of failed tasks: " + num, blk).group(1))
        s = re.search(r"average service time: " + num + r" seconds. \(on Edge: " + num + r", on Cloud: " + num, blk)
        r.update(service=float(s.group(1)), service_edge=float(s.group(2)), service_cloud=float(s.group(3)))
        r["proc"] = float(re.search(r"average processing time: " + num, blk).group(1))
        d = re.search(r"average network delay: " + num + r" seconds. \(LAN delay: " + num + r", MAN delay: " + num + r", WAN delay: " + num, blk)
        r.update(net=float(d.group(1)), lan=float(d.group(2)), wan=float(d.group(4)))
        u = re.search(r"utilization Edge/Cloud/Mobile: " + num + "/" + num, blk)
        r.update(util_edge=float(u.group(1)), util_cloud=float(u.group(2)))
        r["cloud_ratio"] = 100*r["tasks_cloud"]/r["tasks"]
        r["fail_radio_pct"] = 100*r["fail_wlan"]/r["tasks"]
        rows.append(r)
json.dump(rows, open("out/ecs_results.json", "w"), indent=1)
print(len(rows), "runs parsed")

POL = ["RANDOM", "NETWORK_BASED", "UTILIZATION_BASED", "HYBRID_BASED", "PHY_AWARE"]
STY = {"RANDOM": ("C7", "x", ":"), "NETWORK_BASED": ("C1", "s", "--"), "UTILIZATION_BASED": ("C2", "^", "-."),
       "HYBRID_BASED": ("C0", "o", "-"), "PHY_AWARE": ("C3", "D", "-")}


def agg(scen, pol, key):
    rs = [r for r in rows if r["scen"] == scen and r["pol"] == pol]
    devs = sorted({r["dev"] for r in rs})
    mu = [np.mean([r[key] for r in rs if r["dev"] == d]) for d in devs]
    sd = [np.std([r[key] for r in rs if r["dev"] == d]) for d in devs]
    n = [len([r for r in rs if r["dev"] == d]) for d in devs]
    return np.array(devs), np.array(mu), np.array(sd), n


def lineplot(scen, key, ylabel, fname, logy=False):
    fig, ax = plt.subplots(figsize=(W, 2.3))
    for p in POL:
        d, mu, sd, _ = agg(scen, p, key)
        if len(d) == 0: continue
        c, mk, ls = STY[p]
        ax.errorbar(d, mu, yerr=sd, color=c, marker=mk, ls=ls, ms=4, capsize=2, lw=1.2,
                    label=p.replace("_", r"\_") if False else p)
    ax.set_xlabel("Number of mobile devices"); ax.set_ylabel(ylabel)
    if logy: ax.set_yscale("log")
    ax.legend(fontsize=5.6, ncol=3, loc="lower center", bbox_to_anchor=(0.5, 1.0), frameon=False)
    fig.savefig(f"{FIG}/{fname}.pdf"); plt.close(fig)


for scen, tag in [("SIONNA_FR1", "fr1"), ("SIONNA_FR2", "fr2"), ("SIONNA_NAJAH_FR1", "najah_fr1"), ("SIONNA_NAJAH_FR2", "najah_fr2")]:
    if not any(r["scen"] == scen for r in rows): continue
    lineplot(scen, "fail_pct", "Failed tasks [%]", f"ecs_fail_{tag}", logy=True)
    lineplot(scen, "service", "Avg. service time [s]", f"ecs_service_{tag}")
    lineplot(scen, "net", "Avg. network delay [s]", f"ecs_net_{tag}")
    lineplot(scen, "util_edge", "Edge VM utilisation [%]", f"ecs_util_{tag}")
    lineplot(scen, "cloud_ratio", "Tasks offloaded to cloud [%]", f"ecs_cloud_{tag}")

# failure-cause breakdown at the largest device count (FR1 and FR2)
for scen, tag in [("SIONNA_FR1", "fr1"), ("SIONNA_FR2", "fr2"), ("SIONNA_NAJAH_FR1", "najah_fr1"), ("SIONNA_NAJAH_FR2", "najah_fr2")]:
    rs = [r for r in rows if r["scen"] == scen]
    if not rs: continue
    dmax = max(r["dev"] for r in rs)
    pols = [p for p in POL if any(r["pol"] == p for r in rs) and p != "RANDOM"]
    causes = [("fail_wlan", "radio/WLAN"), ("fail_wan", "WAN"), ("fail_man", "MAN"), ("fail_vm", "VM capacity"), ("fail_mob", "mobility")]
    fig, ax = plt.subplots(figsize=(W, 2.3))
    bottom = np.zeros(len(pols))
    for i, (k, lab) in enumerate(causes):
        vals = np.array([np.mean([100*r[k]/r["tasks"] for r in rs if r["pol"] == p and r["dev"] == dmax]) for p in pols])
        ax.bar(range(len(pols)), vals, bottom=bottom, label=lab, color=["C3", "C1", "C4", "C0", "C7"][i])
        bottom += vals
    ax.set_xticks(range(len(pols))); ax.set_xticklabels([p.replace("_BASED", "").replace("UTILIZATION", "UTIL.") for p in pols], fontsize=6.5)
    ax.set_ylabel(f"Failed tasks [%] ({dmax} devices)"); ax.legend(fontsize=6)
    fig.savefig(f"{FIG}/ecs_causes_{tag}.pdf"); plt.close(fig)

# summary table
with open("out/ecs_table.txt", "w") as f:
    for scen in ["SIONNA_FR1", "SIONNA_FR2", "SIONNA_NAJAH_FR1", "SIONNA_NAJAH_FR2"]:
        for d in sorted({r["dev"] for r in rows if r["scen"] == scen}):
            for p in POL:
                rs = [r for r in rows if r["scen"] == scen and r["pol"] == p and r["dev"] == d]
                if not rs: continue
                g = lambda k: (np.mean([r[k] for r in rs]), np.std([r[k] for r in rs]))
                line = f"{scen} {d} {p:18s} n={len(rs)} fail={g('fail_pct')[0]:.2f}+-{g('fail_pct')[1]:.2f} radio={g('fail_radio_pct')[0]:.2f} vm={g('fail_vm')[0]:.0f} wan={g('fail_wan')[0]:.0f} serv={g('service')[0]:.2f}+-{g('service')[1]:.2f} net={g('net')[0]:.3f} util={g('util_edge')[0]:.1f} cloud%={g('cloud_ratio')[0]:.1f}"
                print(line); f.write(line + "\n")
