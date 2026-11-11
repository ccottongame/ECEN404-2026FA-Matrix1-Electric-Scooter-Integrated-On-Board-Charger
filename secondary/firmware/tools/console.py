#!/usr/bin/env python3
"""Serial console for the IOBC firmware that keeps every bench run.

Type commands as on the board (h for help) and press Enter. A line with just a
space (or a single '.') sends the immediate stop. Ctrl-C sends the stop, then
exits.

Each run writes two files to --dir (default secondary/validation/logs):
  <time>[_<note>].txt  every line from the board and every command sent, with
                       host timestamps (raw capture)
  <time>[_<note>].csv  telemetry lines parsed into columns

Needs pyserial (pip install pyserial).
"""
import argparse
import csv
import datetime as dt
import pathlib
import re
import sys
import threading

import serial

COLUMNS = ["time", "mode", "state", "V", "VP", "IA", "IB", "IBAT", "H", "HZ", "D", "PH"]
TELEMETRY = re.compile(r"^(MOT|DAB) (\w+)((?: \w+=-?[\d.]+)+)$")


def main():
    repo = pathlib.Path(__file__).resolve().parents[2]
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", default="/dev/cu.usbmodemCL6500011")
    ap.add_argument("--dir", default=str(repo / "validation" / "logs"))
    ap.add_argument("--note", default="", help="short label added to the file names")
    args = ap.parse_args()

    out = pathlib.Path(args.dir)
    out.mkdir(parents=True, exist_ok=True)
    stem = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    if args.note:
        stem += "_" + re.sub(r"[^\w-]+", "-", args.note)
    raw = open(out / f"{stem}.txt", "w", buffering=1)
    table = open(out / f"{stem}.csv", "w", newline="", buffering=1)
    rows = csv.DictWriter(table, fieldnames=COLUMNS)
    rows.writeheader()

    port = serial.Serial(args.port, 115200, timeout=0.1)
    lock = threading.Lock()
    print(f"logging to {out / stem}.txt and .csv; Ctrl-C stops the board and exits")

    def now():
        return dt.datetime.now().isoformat(timespec="milliseconds")

    def send(text):
        with lock:
            port.write(text.encode())
            raw.write(f"{now()} >> {text!r}\n")

    done = threading.Event()

    def reader():
        buf = b""
        while not done.is_set():
            try:
                chunk = port.read(256)
            except (serial.SerialException, OSError, TypeError):
                return
            if not chunk:
                continue
            sys.stdout.write(chunk.decode(errors="replace"))
            sys.stdout.flush()
            buf += chunk
            while b"\n" in buf:
                line, buf = buf.split(b"\n", 1)
                text = line.decode(errors="replace").strip("\r")
                t = now()
                with lock:
                    raw.write(f"{t} {text}\n")
                m = TELEMETRY.match(text)
                if m:
                    row = {"time": t, "mode": m.group(1), "state": m.group(2)}
                    row.update(kv.split("=") for kv in m.group(3).split())
                    rows.writerow({k: row.get(k, "") for k in COLUMNS})

    thread = threading.Thread(target=reader, daemon=True)
    thread.start()
    try:
        for line in sys.stdin:
            line = line.rstrip("\n")
            if line in (" ", "."):
                send(" ")
            elif line.strip():
                send(line.strip() + "\r")
    except KeyboardInterrupt:
        pass
    finally:
        send(" ")
        print("\nstop sent")
        done.set()
        thread.join(1.0)
        port.close()
        raw.close()
        table.close()


if __name__ == "__main__":
    main()
