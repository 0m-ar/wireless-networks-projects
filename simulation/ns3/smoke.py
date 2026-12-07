"""Validate the packet path and counters before any controller experiment."""
import argparse
import csv
import io
import pathlib
import subprocess
import xml.etree.ElementTree as ET

def validate(directory, contending):
    xml = ET.parse(directory / "backhaul-flowmon.xml").getroot()
    classifier = xml.find("Ipv4FlowClassifier")
    stats = xml.find("FlowStats")
    if classifier is None or stats is None:
        raise AssertionError("Missing IPv4 classifier or flow statistics")
    by_id = {f.attrib["flowId"]: f.attrib for f in stats.findall("Flow")}
    primary = [f.attrib for f in classifier.findall("Flow")
               if f.attrib["destinationPort"] == "9000"
               and f.attrib["sourceAddress"] == "10.0.0.3"]
    assert len(primary) == 1, "Expected one primary flow"
    s = by_id[primary[0]["flowId"]]
    tx, rx = int(s["txPackets"]), int(s["rxPackets"])
    forwarded = int(s["timesForwarded"])
    assert tx >= rx > 0, (tx, rx)
    assert forwarded >= rx, "Received packets must traverse relay"
    if not contending:
        assert rx / tx >= 0.95, "Unexpected low-load loss"
        assert forwarded == rx, "Expected one forwarding hop per received packet"
    else:
        other = [f.attrib for f in classifier.findall("Flow")
                 if f.attrib["destinationPort"] == "9001"]
        assert len(other) == 1, "Missing competing flow"
        assert int(by_id[other[0]["flowId"]]["txPackets"]) > 0
    lines = (directory / "stdout.txt").read_text().splitlines()
    idx = next(i for i, line in enumerate(lines) if line.startswith("run,distance_m,"))
    row = next(csv.DictReader(io.StringIO("\n".join(lines[idx:idx+2]))))
    assert int(row["tx_packets"]) == tx and int(row["rx_packets"]) == rx
    assert abs(float(row["loss_pct"]) - 100*(tx-rx)/tx) < 1e-5
    assert 0 < float(row["goodput_mbps"]) <= float(row["offered_mbps"]) * 1.001
    return dict(row, times_forwarded=forwarded)

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--ns3-root", required=True, type=pathlib.Path)
    p.add_argument("--out", required=True, type=pathlib.Path)
    a = p.parse_args()
    root, out = a.ns3_root.resolve(), a.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for offered, competitor in [(5, 0), (50, 100)]:
        directory = out / f"rate-{offered}-competitor-{competitor}"
        directory.mkdir()
        target = (f"scratch/backhaul-baseline --distance=9 --offered={offered} "
                  f"--competing={competitor} --duration=12 --run=1")
        result = subprocess.run([str(root / "ns3"), "run", target, "--no-build",
                                 "--cwd", str(directory)], cwd=root,
                                capture_output=True, text=True)
        (directory / "stdout.txt").write_text(result.stdout)
        (directory / "stderr.txt").write_text(result.stderr)
        if result.returncode:
            print(result.stdout, result.stderr)
            result.check_returncode()
        rows.append(validate(directory, competitor > 0))
    with (out / "smoke-summary.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print("PASS: both primary flows traverse relay and counters are consistent.")

if __name__ == "__main__":
    main()
