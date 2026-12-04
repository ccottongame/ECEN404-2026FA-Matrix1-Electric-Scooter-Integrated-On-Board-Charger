#!/usr/bin/env python3
"""Processor-in-the-loop (PIL) run: charging firmware against the matrix primary.

Load the PIL image first (LaunchPad on USB; the board is not needed):
    make -C secondary/firmware load-hil
then:
    python3 secondary/firmware/tools/hil_run.py

The charging firmware runs on the C2000 at 20 kHz. src/hil.c replaces the
battery and DAB readings with a real-time model of the integrated system: the
team's matrix converter (120 V rms, 60 Hz, chopped straight to 100 kHz, no DC
link), the HF transformer (Np/Ns 3.25 as designed, or 1 as rewound for the
60 V prototype; 6 uH referred, assumed) and a 10S pack. The model
reads the phase shift back from the ePWM registers. Gates stay off. Reset (or a
power cycle) restores the flash image.

  M1  start refusals: no line, battery full, current over the limit
  M2  line-cycle waveforms during constant current: phase follows the line,
      line current sinusoidal and in phase (power factor)
  M3  design check: phase held fixed over the line cycle (DC-style) vs
      line-synchronous phase
  M4  line lost mid-charge -> fault
  M5  transformer reversed -> "wrong way" fault, recovered by `set pol -1`
  M6  relays refuse to move while charging; control ISR time while charging
  M7  CC/CV charge cycle to completion
"""
import argparse
import datetime as dt
import math
import pathlib
import re
import sys
import threading
import time

import serial

TEL = re.compile(r"^(MOT|DAB) (\w+)((?: \w+=-?[\d.]+)+)$")
KV = re.compile(r"(\w+) (-?[\d.]+)")


class Board:
    def __init__(self, port, log):
        self.ser = serial.Serial(port, 115200, timeout=0.05)
        self.log = log
        self.lines, self.tel = [], []
        self.t0 = time.monotonic()
        self.lock = threading.Lock()
        self.done = threading.Event()
        threading.Thread(target=self._read, daemon=True).start()

    def now(self):
        return time.monotonic() - self.t0

    def _read(self):
        buf = b""
        while not self.done.is_set():
            try:
                chunk = self.ser.read(1024)
            except (serial.SerialException, OSError, TypeError):
                return
            if not chunk:
                continue
            buf += chunk
            while b"\n" in buf:
                raw, buf = buf.split(b"\n", 1)
                text = raw.decode(errors="replace").strip("\r").strip()
                if not text:
                    continue
                t = self.now()
                with self.lock:
                    self.lines.append((t, text))
                    self.log.write(f"{t:9.3f} {text}\n")
                    m = TEL.match(text)
                    if m:
                        row = {"state": m.group(2)}
                        for kv in m.group(3).split():
                            k, v = kv.split("=")
                            try:
                                row[k] = float(v)
                            except ValueError:
                                row[k] = v
                        self.tel.append((t, row))

    def mark(self):
        with self.lock:
            return len(self.lines)

    def send(self, cmd, wait=0.15):
        with self.lock:
            self.log.write(f"{self.now():9.3f} >> {cmd}\n")
        self.ser.write((cmd + "\r").encode())
        time.sleep(wait)

    def wait_for(self, pattern, since, timeout=2.0):
        rx = re.compile(pattern)
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            with self.lock:
                for t, text in self.lines[since:]:
                    if not TEL.match(text) and rx.search(text):
                        return t, text
            time.sleep(0.02)
        return None

    def ask(self, cmd, pattern, timeout=2.0):
        i = self.mark()
        self.send(cmd, wait=0.0)
        return self.wait_for(pattern, i, timeout)

    def hil(self, args=""):
        r = self.ask(("hil " + args).strip(), r"^hil soc ")
        return {k: float(v) for k, v in KV.findall(r[1][4:])} if r else None

    def capture(self):
        i = self.mark()
        self.send("hil cap", wait=0.0)
        if not self.wait_for(r"^cap end", i, 6.0):
            return []
        with self.lock:
            rows = [t for _, t in self.lines[i:] if t.startswith("cap ") and t[4:5] in "-0123456789"]
        return [tuple(map(float, r.split()[1:])) for r in rows]

    def close(self):
        self.done.set()
        self.ser.close()


def pf_of(cap):
    """Power factor and THD-free check over the whole line periods in a capture."""
    v = [c[0] for c in cap]
    i = [c[2] for c in cap]
    p = sum(a * b for a, b in zip(v, i))
    return p / math.sqrt(sum(a * a for a in v) * sum(b * b for b in i)) if any(i) else 0.0


def main():
    repo = pathlib.Path(__file__).resolve().parents[2]
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", default="/dev/cu.usbmodemCL6500011")
    ap.add_argument("--dir", default=str(repo / "validation" / "pil"))
    ap.add_argument("--vac", type=float, default=120.0, help="line V rms (120 design, 60 prototype)")
    ap.add_argument("--n", type=float, default=3.25, help="transformer Np/Ns (3.25 design, 1 as rewound)")
    ap.add_argument("--l", type=float, default=6.0, help="transfer inductance, uH, secondary-referred")
    args = ap.parse_args()
    out = pathlib.Path(args.dir)
    out.mkdir(parents=True, exist_ok=True)
    stem = dt.datetime.now().strftime("%Y%m%d-%H%M%S") + f"_{args.vac:g}V" + ("" if args.l == 6.0 else f"_{args.l:g}uH") + "_pil"
    VAC = f"vac {args.vac:g}"
    log = open(out / f"{stem}.txt", "w", buffering=1)
    b = Board(args.port, log)
    results, cap_emu, cap_fix, ich = [], [], [], []

    def check(tid, name, ok, detail):
        results.append((tid, name, "PASS" if ok else "FAIL", detail))
        print(f"{tid} {'PASS' if ok else 'FAIL'}  {name}: {detail}")

    def reset_model(soc=0.45, emu=1):
        b.send(" ")
        b.ask("clr", r"ok|no fault")
        for a in ("src 1", VAC, f"n {args.n:g}", f"l {args.l:g}", f"soc {soc}", "pol 1", "load 0.05"):
            b.hil(a)
        b.ask("set pol 1", r"ok")
        b.ask("set src 1", r"ok")
        b.ask(f"set emu {emu}", r"ok")
        time.sleep(0.1)

    try:
        b.send(" ")
        time.sleep(0.5)
        if b.hil() is None:
            sys.exit("No reply to `hil`: load the PIL image first (make -C secondary/firmware load-hil).")
        reset_model()
        if not b.ask("mode d", r"mode: DAB|already in that mode", 3.0):
            sys.exit("Could not enter DAB mode: " + str(b.lines[-5:]))

        # M1 start refusals
        b.hil("vac 0")
        time.sleep(0.1)
        r1 = b.ask("chg 1", r"LINE_ON_V|^ok")
        b.send(" ")
        b.hil(VAC)
        b.hil("soc 1")
        time.sleep(0.3)
        r2 = b.ask("chg 1", r"CHG_STOP_V|^ok")
        b.send(" ")
        b.hil("soc 0.45")
        r3 = b.ask("chg 2", r"outside|^ok")
        b.send(" ")
        ok = bool(r1 and "LINE_ON_V" in r1[1] and r2 and "CHG_STOP_V" in r2[1] and r3 and "outside" in r3[1])
        check("M1", "Start refusals", ok, "; ".join(x[1] if x else "no reply" for x in (r1, r2, r3)))

        # M2 line-cycle waveforms at constant current
        reset_model(0.40)
        b.ask("chg 1.5", r"^ok")
        time.sleep(3.0)
        h = b.hil()
        cap_emu = b.capture()
        isr = b.ask("isr", r"^isr last")
        b.send(" ")
        pf = pf_of(cap_emu)
        nc = min(len(cap_emu), 20000 // 60)      # one whole line cycle: the ripple averages out
        ib_avg = sum(c[3] for c in cap_emu[:nc]) / nc if cap_emu else 0
        ok = bool(cap_emu and pf >= 0.99 and abs(ib_avg - 1.55) < 0.15)
        check("M2", "Line-synchronous phase, unity power factor", ok,
              f"power factor {pf:.4f} over the capture (model, whole cycles: {h['pf']:.4f}); "
              f"line current {h['irms']:.2f} A rms; battery current {ib_avg:.2f} A average "
              f"(1.5 A charge + 0.05 A load) with 120 Hz ripple" if h else "no data")

        # M3 design check: fixed phase over the line cycle
        reset_model(0.40, emu=0)
        b.ask("chg 1.5", r"^ok")
        time.sleep(3.0)
        h0 = b.hil()
        cap_fix = b.capture()
        b.send(" ")
        pf0 = pf_of(cap_fix)
        ok = bool(cap_fix and pf0 < 0.95 and pf >= 0.99)
        check("M3", "Design check: fixed vs line-synchronous phase", ok,
              f"fixed phase PF {pf0:.3f} (square-wave line current, peak {h0['ipk']:.2f} A); "
              f"line-synchronous PF {pf:.4f} (peak {h['ipk']:.2f} A)" if h0 and h else "no data")

        # M4 line lost mid-charge
        reset_model(0.45)
        b.ask("chg 1", r"^ok")
        time.sleep(2.0)
        i = b.mark()
        t_cut = b.now()
        b.hil("vac 0")
        f = b.wait_for(r"FAULT", i, 1.0)
        ok = bool(f and "line lost" in f[1])
        check("M4", "Line lost mid-charge", ok,
              f"'{f[1]}' {1000*(f[0]-t_cut):.0f} ms after the cut (serial round trip included)" if f else "no fault")

        # M5 reversed transformer
        reset_model(0.45)
        b.hil("pol -1")
        i = b.mark()
        b.ask("chg 1", r"^ok")
        f = b.wait_for(r"FAULT", i, 3.0)
        b.ask("clr", r"ok")
        b.ask("set pol -1", r"ok")
        b.ask("chg 1", r"^ok")
        n0 = len(b.tel)
        time.sleep(3.0)
        with b.lock:                                   # line-cycle average, not the instantaneous ripple
            rows = [r for _, r in b.tel[n0:] if r.get("state") == "DAB_CHG" and "IAVG" in r]
        iavg = rows[-1]["IAVG"] if rows else None
        b.send(" ")
        ok = bool(f and "wrong way" in f[1] and iavg is not None and iavg > 0.8)
        check("M5", "Reversed transformer detected and corrected", ok,
              (f"'{f[1]}'; after `set pol -1` line-cycle average charge current {iavg:.2f} A (1 A command)"
               if iavg is not None else f"'{f[1]}'; no telemetry after `set pol -1`") if f else "no fault")

        # M6 relay interlock and ISR time
        reset_model(0.45)
        b.ask("chg 1", r"^ok")
        time.sleep(1.0)
        r = b.ask("mode m", r"stop|mode:")
        b.send(" ")
        time.sleep(0.3)
        r2 = b.ask("mode m", r"mode: motor", 3.0)
        b.ask("mode d", r"mode: DAB", 3.0)
        m = re.search(r"worst ([\d.]+) us", isr[1]) if isr else None
        isr_us = float(m.group(1)) if m else None
        ok = bool(r and "stop" in r[1] and r2 and isr_us is not None and isr_us < 50)
        check("M6", "Relay interlock and ISR time", ok,
              f"mode m while charging: '{r[1] if r else 'no reply'}'; after stop: relays move; "
              f"worst control ISR while charging {isr_us} us of 50 us (includes the on-chip model)")

        # M7 full CC/CV charge
        reset_model(0.45)
        i0 = len(b.tel)
        t_start = b.now()
        b.ask("chg 1.5", r"^ok")
        done = b.wait_for(r"charge done", b.mark(), timeout=240)
        t_end = b.now()
        ich = [(t - t_start, r["IAVG"], r["VAVG"], r["PH"]) for t, r in b.tel[i0:]
               if r.get("state") == "DAB_CHG" and "IAVG" in r]
        cc = [x[1] for x in ich if x[0] > 2.0 and x[2] < 38.3]
        vmax = max((x[2] for x in ich), default=0)
        ok = bool(done and cc and abs(sum(cc) / len(cc) - 1.5) <= 0.1 and vmax <= 40.05)
        check("M7", "CC/CV charge cycle on the matrix source", ok,
              f"CC {sum(cc)/len(cc):.2f} A (command 1.5 A); peak V {vmax:.2f} V (stop 40.0 V); "
              f"'{done[1] if done else 'no finish'}' after {t_end - t_start:.0f} s" if cc else "no CC data")
    finally:
        b.send(" ")
        time.sleep(0.3)
        b.close()
        log.close()

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    maroon, grey = "#500000", "#888888"

    if ich:
        fig, ax = plt.subplots(3, 1, figsize=(7, 6.4), sharex=True)
        t = [x[0] for x in ich]
        ax[0].plot(t, [x[1] for x in ich], color=maroon)
        ax[0].axhline(1.5, ls="--", color=grey, lw=0.8)
        ax[0].set_ylabel("Charge current,\nline-cycle avg (A)")
        ax[1].plot(t, [x[2] for x in ich], color=maroon)
        ax[1].axhline(40.0, ls="--", color=grey, lw=0.8)
        ax[1].set_ylabel("Battery voltage (V)")
        ax[2].plot(t, [x[3] for x in ich], color=maroon)
        ax[2].set_ylabel("Phase shift at\nline crest (deg)")
        ax[2].set_xlabel("Time (s)")
        for a in ax:
            a.grid(alpha=0.3)
        fig.suptitle("CC/CV charge from the matrix primary (PIL)")
        fig.tight_layout()
        fig.savefig(out / f"{stem}_charge.png", dpi=150)

    if cap_emu:
        fig, ax = plt.subplots(2, 1, figsize=(7, 5), sharex=True)
        for k, (cap, name) in enumerate(((cap_emu, "Line-synchronous phase"), (cap_fix, "Phase fixed over the line cycle"))):
            if not cap:
                continue
            tt = [n / 20.0 for n in range(len(cap))]
            ax[k].plot(tt, [c[0] / 100 for c in cap], color=grey, label="Line voltage (V ÷ 100)")
            ax[k].plot(tt, [c[2] for c in cap], color=maroon, label="Line current (A)")
            ax2 = ax[k].twinx()
            ax2.plot(tt, [c[1] for c in cap], color="#1E7B34", lw=1, label="Phase shift (deg)")
            ax2.set_ylabel("Phase (deg)", color="#1E7B34")
            ax2.set_ylim(0, 5 * (int(max(c[1] for c in cap_emu + cap_fix) / 5) + 1))
            ax[k].set_title(f"{name}: PF {pf_of(cap):.3f}", fontsize=10)
            ax[k].grid(alpha=0.3)
            ax[k].legend(loc="lower left", fontsize=8)
        ax[1].set_xlabel("Time (ms), 20 kHz control samples")
        fig.tight_layout()
        fig.savefig(out / f"{stem}_line.png", dpi=150)

    with open(out / f"{stem}.md", "w") as f:
        f.write(f"# PIL run {stem}\n\nCharging firmware on the F28P65x LaunchPad at 20 kHz. On-chip model of the "
                f"integrated system: matrix converter from {args.vac:g} V rms 60 Hz to 100 kHz (no DC link), transformer "
                f"Np/Ns {args.n:g} with {args.l:g} µH (assumed) referred to the secondary, averaged SPS DAB, 10S pack 34–41 V, 0.12 Ω, capacity shrunk to "
                "120 A·s. Phase read back from the ePWM registers. Gates held off.\n\n"
                "| Test | Result | Detail |\n|---|---|---|\n")
        for tid, name, res, detail in results:
            f.write(f"| {tid} {name} | {res} | {detail} |\n")
    print(f"\n{sum(r[2] == 'PASS' for r in results)}/{len(results)} pass. Files: {out / stem}.*")


if __name__ == "__main__":
    main()
