"""Generates a self-contained Colab notebook: every script is written by a %%writefile cell,
so nothing has to be uploaded."""
import json, sys

W = "."
N = "."
src = {k: open(p).read() for k, p in {
    "sionna_radio.py": f"{W}/sionna_radio.py",
    "sionna_phy_bler.py": f"{W}/sionna_phy_bler.py",
    "plot_radio.py": f"{W}/plot_radio.py",
    "build_najah_scene.py": f"{N}/build_najah_scene.py",
    "osm_najah.json": f"{N}/osm_najah.json",
}.items()}

cells = []
def md(s): cells.append({"cell_type": "markdown", "metadata": {}, "source": s})
def code(s): cells.append({"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": s})

md("# Sionna-in-the-Loop Edge Computing – Colab demo\n"
   "**Abdalrheem Hasan Mohammad Salah** – An-Najah National University – Wireless Communications (Dr. Jehad M. Hamamreh)\n\n"
   "**How to run:** `Runtime → Change runtime type → T4 GPU` (CPU also works, just slower), then `Runtime → Run all`.\n"
   "Nothing needs to be uploaded: every script is created by the `%%writefile` cells below.\n\n"
   "| Step | What |\n|---|---|\n| 1 | install Sionna 2.2.0 |\n| 2 | write the project scripts and the OpenStreetMap data of An-Najah New Campus |\n"
   "| 3 | build the An-Najah 3D scene (no Blender) |\n| 4 | Sionna RT + SYS on the An-Najah campus and on the Munich scene → rate tables |\n"
   "| 5 | Sionna PHY 5G NR PUSCH BLER |\n| 6 | figures + link budget |")
code("# 1) Install (about 1-2 min). On a CPU runtime Dr.Jit needs LLVM, which is installed here too.\n"
     "import subprocess, sys, shutil\n"
     "%pip install -q sionna==2.2.0 shapely trimesh mapbox_earcut\n"
     "gpu = shutil.which('nvidia-smi') is not None\n"
     "if not gpu:\n"
     "    !apt-get -qq install -y llvm > /dev/null\n"
     "print('GPU runtime' if gpu else 'CPU runtime (LLVM back-end)')")
code("# If this cell raises an import error: Runtime -> Restart session, then run this cell and the next ones again\n"
     "import sionna, mitsuba as mi\n"
     "print('Sionna', sionna.__version__, '| Mitsuba', mi.__version__)\n"
     "import os\n"
     "QUICK = '' if gpu else '1'   # fewer rays / MCS on CPU so the demo finishes in a few minutes\n"
     "os.environ['QUICK'] = QUICK\n"
     "os.makedirs('najah_data', exist_ok=True)")
md("## 2) Project scripts and OpenStreetMap data")
for name in ["build_najah_scene.py", "sionna_radio.py", "sionna_phy_bler.py", "plot_radio.py"]:
    code(f"%%writefile {name}\n" + src[name])
code("%%writefile osm_najah.json\n" + src["osm_najah.json"])
md("## 3) Build the An-Najah New Campus scene from OpenStreetMap")
code("!python build_najah_scene.py\n"
     "import sionna.rt as rt\n"
     "scene = rt.load_scene('najah_scene/najah.xml')\n"
     "print(list(scene.objects))")
md("## 4) Ray tracing + 5G link adaptation (rate tables for EdgeCloudSim)\n"
   "`REF_RATE` keeps the same throughput scale as in the report (median 3.5 GHz link of the Munich study).")
code("!SCENE=najah OUT=out_najah REF_RATE=531248044.97 python sionna_radio.py 2>&1 | grep -v Warn")
code("!SCENE=munich OUT=out python sionna_radio.py 2>&1 | grep -v Warn")
code("from IPython.display import Image, display\n"
     "for f in ['out_najah/render_3p5GHz.png', 'out_najah/render_28GHz.png', 'out/render_3p5GHz.png']:\n"
     "    if os.path.exists(f):\n"
     "        print(f); display(Image(f, width=700))")
code("import pandas as pd\n"
     "for f in ['out_najah/rate_table_3p5GHz.csv', 'out/rate_table_3p5GHz.csv']:\n"
     "    t = pd.read_csv(f)\n"
     "    print(f, '| users:', len(t), '| radio outage: %.1f %%' % (100*t.outage.mean()), '| median DL SINR: %.1f dB' % t.sinr_dl_db.median())\n"
     "t.head()")
md("## 5) 5G NR PUSCH link-level BLER (Sionna PHY) – validation of the abstraction")
code("!OUT=out python sionna_phy_bler.py 2>&1 | grep MCS")
md("## 6) Figures")
code("!OUT=out FIG=fig python plot_radio.py > /dev/null 2>&1\n"
     "!OUT=out_najah FIG=fig_najah python plot_radio.py > /dev/null 2>&1\n"
     "!ls fig fig_najah")
md("## Wavelength and link budget (Sep 29 lecture)\n$\\lambda=c/f$, FSPL $=20\\log_{10}d+20\\log_{10}f_{GHz}+32.44$ dB")
code("import numpy as np\n"
     "for name,f,B,nf,g in [('Wi-Fi 2.4',2.4,20e6,7,0),('Wi-Fi 5',5.0,80e6,7,0),('NR n78',3.5,100e6,5,0),('NR n257',28,400e6,7,18)]:\n"
     "    lam=3e8/(f*1e9); d3=np.hypot(100,10.5)\n"
     "    fspl=20*np.log10(100)+20*np.log10(f)+32.44; umi=32.4+21*np.log10(d3)+20*np.log10(f)\n"
     "    N=-174+10*np.log10(B)+nf; snr=23+g-umi-N\n"
     "    print(f'{name:10s} lambda={lam*100:5.2f} cm  FSPL={fspl:5.1f} dB  UMi-LOS={umi:5.1f} dB  N={N:6.1f} dBm  SNR={snr:5.1f} dB')")
md("The rate tables (`out*/rate_table_*.csv`) are copied to `scripts/tutorial3/sionna/` of EdgeCloudSim; "
   "see `README.md` for the Java part (SionnaNetworkModel + PHY_AWARE).")
nb = {"cells": cells, "metadata": {"kernelspec": {"name": "python3", "display_name": "Python 3"},
      "accelerator": "GPU", "colab": {"provenance": []}}, "nbformat": 4, "nbformat_minor": 5}
for i, c in enumerate(nb["cells"]):
    c["id"] = f"cell-{i:02d}"
json.dump(nb, open(sys.argv[1], "w"), indent=1)
print("cells:", len(cells))
