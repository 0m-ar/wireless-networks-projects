"""Run the fixed-rate baseline matrix with isolated output directories."""
import argparse
import csv
import io
import itertools
import pathlib
import subprocess

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--ns3-root", required=True, type=pathlib.Path)
    p.add_argument("--out", required=True, type=pathlib.Path)
    p.add_argument("--runs", type=int, default=5)
    p.add_argument("--duration", type=float, default=40)
    a = p.parse_args()
    root = a.ns3_root.resolve()
    out = a.out.resolve()
    if a.runs < 1 or a.duration < 12:
        p.error("runs >= 1 and duration >= 12 required")
    if out.exists():
        p.error("output directory must not exist")
    if not (root / "scratch/backhaul-baseline.cc").is_file():
        p.error("copy backhaul-baseline.cc to ns-3 scratch/ first")
    out.mkdir(parents=True)
    subprocess.run([str(root / "ns3"), "build", "backhaul-baseline"], cwd=root, check=True)
    rows = []
    for distance, offered, competing, run in itertools.product(
            (9, 18, 30), (50, 100, 150), (0, 100), range(1, a.runs+1)):
        name = f"d{distance}-o{offered}-c{competing}-r{run}"
        target = out / name
        target.mkdir()
        command = (f"scratch/backhaul-baseline --distance={distance} "
                   f"--offered={offered} --competing={competing} "
                   f"--run={run} --duration={a.duration}")
        result = subprocess.run([str(root / "ns3"), "run", "--no-build",
                                 "--cwd", str(target), command], cwd=root,
                                capture_output=True, text=True)
        (target / "stdout.txt").write_text(result.stdout)
        (target / "stderr.txt").write_text(result.stderr)
        result.check_returncode()
        lines = result.stdout.splitlines()
        idx = next(i for i, line in enumerate(lines) if line.startswith("run,distance_m,"))
        row = next(csv.DictReader(io.StringIO("\n".join(lines[idx:idx+2]))))
        if int(row["run"]) != run or int(row["tx_packets"]) <= 0:
            raise RuntimeError(f"Invalid counters: {name}")
        if not (0 <= float(row["loss_pct"]) <= 100):
            raise RuntimeError(f"Invalid loss: {name}")
        rows.append(row)
        with (out / "baseline.csv").open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(row))
            writer.writeheader()
            writer.writerows(rows)
    print(f"Completed {len(rows)} baseline runs: {out / 'baseline.csv'}")

if __name__ == "__main__":
    main()
