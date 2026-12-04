"""Figures and numbers comparing the charging firmware with the INTELEC 2024 IOBC paper
(Huang, Rana, Gupta, Enjeti, Basu, DOI 10.1109/INTELEC60315.2024.10678977).
1) THD of the PIL line current (paper Fig. 10: 4.04 % with TPS in Simulink).
2) Peak and RMS secondary current over the line cycle, SPS (firmware) vs minimum-RMS TPS
   (paper TABLE III, solved numerically), 120 V, 3.25:1, 6 uH assumed, 1.5 A charge."""
import re, glob, numpy as np, json, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
exec(open("sps_vs_tps.py").read().split('if __name__')[0])

def thd(path):
    caps, cur = [], None
    for l in open(path):
        if "cap begin" in l: cur = []
        elif "cap end" in l: caps.append(cur); cur = None
        elif cur is not None:
            m = re.search(r"cap (\S+) (\S+) (\S+) (\S+)", l)
            if m: cur.append([float(x) for x in m.groups()])
    c = np.array(caps[0]); i = c[:, 2]; t = np.arange(len(i)) / 20e3
    A = np.column_stack([np.sin(2*np.pi*60*t), np.cos(2*np.pi*60*t), np.ones_like(t)])
    coef, *_ = np.linalg.lstsq(A, i, rcond=None)
    fund = A[:, :2] @ coef[:2]; res = i - fund - coef[2]
    return float(np.sqrt(np.mean(res**2)) / np.sqrt(np.mean(fund**2)) * 100)

out = {}
for f in sorted(glob.glob("../pil/*_pil.txt")):
    out["THD_" + f.split("/")[-1].split("_pil")[0]] = round(thd(f), 2)

vrms, n, L, vo = 120, 3.25, 6e-6, 38.0
vm = vrms*np.sqrt(2); vb = n*vo; ib = vb/(2*np.pi*1e5*L*n*n); jm = (2*1.55*vo/vm)/ib; M = vm/vb
ang = (np.arange(30)+0.5)*np.pi/30
ps, pt, rs, rt, pq, rq = [], [], [], [], [], []

def sec_only(m, j, n=60):
    """d1 = 1 (matrix unchanged), secondary inner phase d2 chosen for minimum peak current."""
    D2 = np.linspace(0.02, 1, n); D1 = np.ones_like(D2); lo = np.zeros_like(D2); hi = np.ones_like(D2)
    for _ in range(24):
        mid = (lo+hi)/2; jj, _ = jr(m, D1, D2, mid); lo, hi = np.where(jj < j, mid, lo), np.where(jj < j, hi, mid)
    dl = (lo+hi)/2; jj, _ = jr(m, D1, D2, dl); ok = np.abs(jj-j) < 2e-3*max(j, .02)
    best = None
    for k in np.where(ok)[0]:
        vab = m*pulses(np.array([np.pi]), np.array([0.]))[0]; vcd = pulses(np.array([D2[k]*np.pi]), np.array([dl[k]*np.pi/2]))[0]
        i = np.cumsum(vab-vcd)*(2*np.pi/N); i -= i.mean(); p = np.abs(i).max()
        if best is None or p < best[0]: best = (p, np.sqrt(np.mean(i**2)))
    return best
for a in ang:
    m, j = M*np.sin(a), jm*np.sin(a)
    for (d1, d2, dl), P, R in (((1.0, 1.0, sps_delta(j)), ps, rs), (tps_min(m, j)[1:], pt, rt)):
        vab = m*pulses(np.array([d1*np.pi]), np.array([0.]))[0]; vcd = pulses(np.array([d2*np.pi]), np.array([dl*np.pi/2]))[0]
        i = np.cumsum(vab-vcd)*(2*np.pi/N); i -= i.mean()
        P.append(np.abs(i).max()*ib*n); R.append(np.sqrt(np.mean(i**2))*ib*n)
    p, r = sec_only(m, j)
    if p*ib*n > ps[-1]: p, r = ps[-1]/(ib*n), rs[-1]/(ib*n)   # d2 = 1 (plain SPS) is also a secondary-only choice
    pq.append(p*ib*n); rq.append(r*ib*n)
out.update(peak_SPS_A=round(max(ps), 2), peak_TPS_A=round(max(pt), 2),
           rms_SPS_A=round(float(np.sqrt(np.mean(np.square(rs)))), 2), rms_TPS_A=round(float(np.sqrt(np.mean(np.square(rt)))), 2),
           peak_secondary_only_A=round(max(pq), 2), rms_secondary_only_A=round(float(np.sqrt(np.mean(np.square(rq)))), 2))
json.dump(out, open("paper_compare.json", "w"), indent=1); print(out)

M_, G = "#500000", "#1E7B34"
plt.rcParams.update({"font.family": "Arial", "font.size": 11})
fig, ax = plt.subplots(figsize=(6.4, 3.9))
x = np.degrees(ang)
ax.plot(x, ps, color=M_, lw=2.2, label=f"SPS, firmware now (eq. 7): peak {max(ps):.1f} A, rms {out['rms_SPS_A']:.1f} A")
ax.plot(x, pq, color="#C07A00", lw=2.2, label=f"+ secondary inner phase d2 only: peak {max(pq):.1f} A, rms {out['rms_secondary_only_A']:.1f} A")
ax.plot(x, pt, color=G, lw=2.2, label=f"Optimal TPS (Table III): peak {max(pt):.1f} A, rms {out['rms_TPS_A']:.1f} A")
ax.axhline(8.0, color="#555", lw=1.2, ls=":"); ax.text(2, 8.35, "8 A leg-current hardware trip", color="#555", fontsize=10)
ax.set_xlim(0, 180); ax.set_ylim(0, max(ps)*1.12)
ax.set_xlabel("Line angle (deg), half line cycle"); ax.set_ylabel("Peak secondary current (A)")
ax.set_title("1.5 A charge, 120 V, 3.25:1, 6 µH (assumed)", fontsize=11)
ax.grid(alpha=0.3); ax.legend(fontsize=9, loc="upper left")
fig.tight_layout(); fig.savefig("sps_vs_tps.png", dpi=200)
