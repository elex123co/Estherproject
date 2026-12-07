#!/usr/bin/env python3
"""Forward finished network flows from a flow extractor's CSV to a running Viona live session.

    packets --> CICFlowMeter --> flows.csv --> this script --> POST /api/realtime/ingest --> detector --> dashboard

Standard library only. Examples:

    # one-off: send every row of a finished CSV
    python sensor/forward_flows.py flows.csv --api http://localhost:8000 --start

    # keep watching a CSV that CICFlowMeter is still writing
    python sensor/forward_flows.py flows.csv --api http://localhost:8000 --follow

The model expects the 62 features it was trained on. This script renames the column names that
CICFlowMeter v3 writes to the names used in the CICIDS2017 files, and it refuses to send a row
that is missing any feature. It never fills in a value it does not have.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import sys
import time
import urllib.error
import urllib.request

FEATURES = [
    "Destination Port",
    "Flow Duration",
    "Total Fwd Packets",
    "Total Backward Packets",
    "Total Length of Fwd Packets",
    "Total Length of Bwd Packets",
    "Fwd Packet Length Max",
    "Fwd Packet Length Min",
    "Fwd Packet Length Mean",
    "Fwd Packet Length Std",
    "Bwd Packet Length Max",
    "Bwd Packet Length Min",
    "Bwd Packet Length Mean",
    "Bwd Packet Length Std",
    "Flow Bytes/s",
    "Flow Packets/s",
    "Flow IAT Mean",
    "Flow IAT Std",
    "Flow IAT Max",
    "Flow IAT Min",
    "Fwd IAT Total",
    "Fwd IAT Mean",
    "Fwd IAT Std",
    "Fwd IAT Max",
    "Fwd IAT Min",
    "Bwd IAT Total",
    "Bwd IAT Mean",
    "Bwd IAT Std",
    "Bwd IAT Max",
    "Bwd IAT Min",
    "Fwd PSH Flags",
    "Fwd URG Flags",
    "Fwd Header Length",
    "Bwd Header Length",
    "Fwd Packets/s",
    "Bwd Packets/s",
    "Min Packet Length",
    "Max Packet Length",
    "Packet Length Mean",
    "Packet Length Std",
    "Packet Length Variance",
    "FIN Flag Count",
    "RST Flag Count",
    "PSH Flag Count",
    "ACK Flag Count",
    "URG Flag Count",
    "Down/Up Ratio",
    "Average Packet Size",
    "Subflow Fwd Bytes",
    "Subflow Bwd Bytes",
    "Init_Win_bytes_forward",
    "Init_Win_bytes_backward",
    "act_data_pkt_fwd",
    "min_seg_size_forward",
    "Active Mean",
    "Active Std",
    "Active Max",
    "Active Min",
    "Idle Mean",
    "Idle Std",
    "Idle Max",
    "Idle Min"
]

# CICFlowMeter v3 column name -> name used by the trained model (CICIDS2017 names)
ALIASES = {
    "Dst Port": "Destination Port",
    "Tot Fwd Pkts": "Total Fwd Packets",
    "Tot Bwd Pkts": "Total Backward Packets",
    "TotLen Fwd Pkts": "Total Length of Fwd Packets",
    "TotLen Bwd Pkts": "Total Length of Bwd Packets",
    "Fwd Pkt Len Max": "Fwd Packet Length Max",
    "Fwd Pkt Len Min": "Fwd Packet Length Min",
    "Fwd Pkt Len Mean": "Fwd Packet Length Mean",
    "Fwd Pkt Len Std": "Fwd Packet Length Std",
    "Bwd Pkt Len Max": "Bwd Packet Length Max",
    "Bwd Pkt Len Min": "Bwd Packet Length Min",
    "Bwd Pkt Len Mean": "Bwd Packet Length Mean",
    "Bwd Pkt Len Std": "Bwd Packet Length Std",
    "Flow Byts/s": "Flow Bytes/s",
    "Flow Pkts/s": "Flow Packets/s",
    "Fwd IAT Tot": "Fwd IAT Total",
    "Bwd IAT Tot": "Bwd IAT Total",
    "Fwd Header Len": "Fwd Header Length",
    "Bwd Header Len": "Bwd Header Length",
    "Fwd Pkts/s": "Fwd Packets/s",
    "Bwd Pkts/s": "Bwd Packets/s",
    "Pkt Len Min": "Min Packet Length",
    "Pkt Len Max": "Max Packet Length",
    "Pkt Len Mean": "Packet Length Mean",
    "Pkt Len Std": "Packet Length Std",
    "Pkt Len Var": "Packet Length Variance",
    "FIN Flag Cnt": "FIN Flag Count",
    "RST Flag Cnt": "RST Flag Count",
    "PSH Flag Cnt": "PSH Flag Count",
    "ACK Flag Cnt": "ACK Flag Count",
    "URG Flag Cnt": "URG Flag Count",
    "Pkt Size Avg": "Average Packet Size",
    "Subflow Fwd Byts": "Subflow Fwd Bytes",
    "Subflow Bwd Byts": "Subflow Bwd Bytes",
    "Init Fwd Win Byts": "Init_Win_bytes_forward",
    "Init Bwd Win Byts": "Init_Win_bytes_backward",
    "Fwd Act Data Pkts": "act_data_pkt_fwd",
    "Fwd Seg Size Min": "min_seg_size_forward"
}


def clean(name: str) -> str:
    name = name.strip()
    return ALIASES.get(name, name)


def to_number(raw: str):
    raw = (raw or "").strip()
    if raw == "":
        return None
    try:
        value = float(raw)
    except ValueError:
        return None
    return value if math.isfinite(value) else None


def check_header(header: list[str]) -> dict[str, str]:
    """Map the file's columns to model features. Exit with a clear list if any feature is missing."""
    mapping = {clean(h): h for h in header}
    missing = [f for f in FEATURES if f not in mapping]
    if missing:
        sys.exit("The CSV does not provide %d of the model's %d features, so nothing was sent.\n  Missing: %s\n"
                 "  Use CICFlowMeter v3 (or the CICIDS2017 CSV format) as the flow extractor."
                 % (len(missing), len(FEATURES), ", ".join(missing)))
    return {f: mapping[f] for f in FEATURES}


class Viona:
    def __init__(self, api: str, key: str | None):
        self.api = api.rstrip("/")
        self.headers = {"Content-Type": "application/json"}
        if key:
            self.headers["X-Viona-Key"] = key

    def call(self, path: str, payload: dict | None = None):
        req = urllib.request.Request(self.api + path, data=json.dumps(payload).encode() if payload is not None else None,
                                     headers=self.headers, method="POST" if payload is not None else "GET")
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.loads(resp.read() or b"{}")
        except urllib.error.HTTPError as exc:
            sys.exit("Viona answered %d on %s: %s" % (exc.code, path, exc.read().decode(errors="replace")[:400]))
        except urllib.error.URLError as exc:
            sys.exit("Cannot reach Viona at %s (%s)" % (self.api, exc.reason))

    def send(self, flows: list[dict]) -> int:
        sent = 0
        while flows:
            batch, flows = flows[:200], flows[200:]
            try:
                sent += self.call("/api/realtime/ingest", {"flows": batch}).get("accepted", 0)
            except SystemExit as exc:  # queue full (429): wait and retry once
                if "429" in str(exc):
                    time.sleep(1.0)
                    sent += self.call("/api/realtime/ingest", {"flows": batch}).get("accepted", 0)
                else:
                    raise
        return sent


def rows_from(path: str, follow: bool):
    """Yield dict rows. With follow=True keep waiting for new lines, like tail -f."""
    with open(path, newline="", encoding="utf-8", errors="replace") as fh:
        header_line = fh.readline()
        while follow and not header_line.strip():
            time.sleep(0.5)
            header_line = fh.readline()
        header = next(csv.reader([header_line]))
        mapping = check_header(header)
        yield mapping
        buffer = ""
        while True:
            chunk = fh.readline()
            if not chunk:
                if not follow:
                    return
                time.sleep(0.3)
                continue
            buffer += chunk
            if not buffer.endswith("\n"):  # partial line still being written
                continue
            line, buffer = buffer, ""
            values = next(csv.reader([line]), None)
            if values and len(values) == len(header):
                yield dict(zip(header, values))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("csv", help="flow CSV written by CICFlowMeter")
    ap.add_argument("--api", default=os.environ.get("VIONA_API", "http://localhost:8000"))
    ap.add_argument("--key", default=os.environ.get("VIONA_KEY"), help="Viona access key, if one is set")
    ap.add_argument("--follow", action="store_true", help="keep watching the file for new flows")
    ap.add_argument("--start", action="store_true", help="start a live session first")
    ap.add_argument("--minutes", type=int, default=15, help="session length when --start is used (default 15)")
    args = ap.parse_args()

    viona = Viona(args.api, args.key)
    if args.start:
        started = viona.call("/api/realtime/sessions", {"mode": "live", "max_duration_seconds": args.minutes * 60})
        print("Started live session:", started.get("state", started))

    source = rows_from(args.csv, args.follow)
    mapping = next(source)
    pending, total, last = [], 0, time.time()
    try:
        for row in source:
            pending.append({f: to_number(row[col]) for f, col in mapping.items()})
            if len(pending) >= 100 or (pending and time.time() - last > 0.5):
                total += viona.send(pending)
                pending, last = [], time.time()
                print("\rflows sent: %d" % total, end="", flush=True)
        if pending:
            total += viona.send(pending)
    except KeyboardInterrupt:
        pass
    print("\rflows sent: %d" % total)


if __name__ == "__main__":
    main()
