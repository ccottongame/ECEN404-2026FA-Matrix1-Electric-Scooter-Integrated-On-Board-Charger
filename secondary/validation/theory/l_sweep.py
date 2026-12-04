"""Peak and line-cycle RMS secondary current vs transfer inductance (secondary-referred) at 1.5 A charge,
120 V, 3.25:1: SPS (firmware), secondary inner phase only, optimal TPS (Huang et al., INTELEC 2024, Table III)."""
import numpy as np, json, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
src = open("paper_compare.py").read()
exec(src.split('def thd')[0])
exec('def sec_only' + src.split('def sec_only')[1].split('for a in ang')[0])
def run(L, vrms=120, n=3.25, vo=38.0, pts=20):
    vm = vrms*2**.5; vb = n*vo; ib = vb/(2*np.pi*1e5*L*n*n); jm = (2*1.55*vo/vm)/ib; M = vm/vb
    res = {k: [[], []] for k in ("SPS", "sec", "TPS")}
    for a in (np.arange(pts)+.5)*np.pi/pts:
        m, j = M*np.sin(a), jm*np.sin(a)
        for key, (d1, d2, dl) in (("SPS", (1, 1, sps_delta(j))), ("TPS", tps_min(m, j)[1:])):
            vab = m*pulses(np.array([d1*np.pi]), np.array([0.]))[0]; vcd = pulses(np.array([d2*np.pi]), np.array([dl*np.pi/2]))[0]
            i = np.cumsum(vab-vcd)*(2*np.pi/N); i -= i.mean()
            res[key][0].append(np.abs(i).max()*ib*n); res[key][1].append(np.sqrt(np.mean(i**2))*ib*n)
        p, r = sec_only(m, j)
        if p*ib*n > res["SPS"][0][-1]: p, r = res["SPS"][0][-1]/(ib*n), res["SPS"][1][-1]/(ib*n)
        res["sec"][0].append(p*ib*n); res["sec"][1].append(r*ib*n)
    return {k: (float(max(v[0])), float(np.sqrt(np.mean(np.square(v[1]))))) for k, v in res.items()}, float(jm)
Ls = [4, 6, 9, 12, 15, 18]
data = {L: run(L*1e-6) for L in Ls}
json.dump({str(k): v for k, v in data.items()}, open("l_sweep.json", "w"), indent=1)
for L in Ls: print(L, data[L])
M_, G, O = "#500000", "#1E7B34", "#C07A00"
plt.rcParams.update({"font.family": "Arial", "font.size": 11})
fig, (a1, a2) = plt.subplots(1, 2, figsize=(8.2, 3.6))
for key, col, lab in (("SPS", M_, "SPS (firmware, eq. 7)"), ("sec", O, "SPS + secondary d2"), ("TPS", G, "Optimal TPS (Table III)")):
    a1.plot(Ls, [data[L][0][key][0] for L in Ls], "o-", color=col, lw=2, ms=4, label=lab)
    a2.plot(Ls, [data[L][0][key][1] for L in Ls], "o-", color=col, lw=2, ms=4, label=lab)
a1.axhline(8, color="#555", ls=":", lw=1.2); a1.text(13.8, 8.4, "8 A trip", ha="right", color="#555", fontsize=10)
a1.axvspan(14, 19, color="#e9d8d8", zorder=0); a2.axvspan(14, 19, color="#e9d8d8", zorder=0)
a1.text(16.5, 22, "target\n≈15 µH", ha="center", fontsize=10, color=M_)
a1.set_title("Peak secondary current", fontsize=11); a2.set_title("RMS over the line cycle", fontsize=11)
for a in (a1, a2):
    a.set_xlabel("Transfer inductance, secondary-referred (µH)"); a.grid(alpha=0.3); a.set_xlim(3, 19)
a1.set_ylabel("A"); a1.set_ylim(0, 26); a2.set_ylim(0, 6)
a2.legend(fontsize=9, loc="upper right")
fig.suptitle("1.5 A charge, 120 V, 3.25:1", fontsize=11)
fig.tight_layout(); fig.savefig("l_sweep.png", dpi=200)
