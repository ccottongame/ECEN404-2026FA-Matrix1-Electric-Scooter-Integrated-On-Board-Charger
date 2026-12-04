"""SPS (as implemented in the firmware) vs minimum-RMS TPS (INTELEC 2024 IOBC paper, TABLE III),
over one line cycle at this project's operating points. Per-unit as in the paper, eqs. (3)-(8):
Vbase = n Vo, Zbase = 2 pi fs L, m = |vg| / Vbase, j = grid current / Ibase.
TPS optimum found numerically (grid over d1, d2; delta solved for the required j), then
spot-checked against the paper's closed-form TABLE III. Usage: python3 sps_vs_tps.py"""
import numpy as np, json, sys
N = 1440
th = np.linspace(0, 2*np.pi, N, endpoint=False)

def pulses(width, shift):
    a = np.mod(th[None, :] - shift[:, None] + np.pi, 2*np.pi) - np.pi
    b = np.mod(th[None, :] - shift[:, None], 2*np.pi) - np.pi
    return (np.abs(a) < width[:, None]/2).astype(float) - (np.abs(b) < width[:, None]/2)

def jr(m, d1, d2, dl):
    """vectorised: transferred grid current j and RMS inductor current (pu)."""
    vab = m * pulses(d1*np.pi, np.zeros_like(d1)); vcd = pulses(d2*np.pi, dl*np.pi/2)
    i = np.cumsum(vab - vcd, axis=1) * (2*np.pi/N); i -= i.mean(axis=1, keepdims=True)
    return (vab*i).mean(axis=1)/m, np.sqrt((i**2).mean(axis=1))

def sps_delta(j): return 1 - np.sqrt(1 - 4*j/np.pi)

def tps_min(m, j, n=26):
    g = np.linspace(0.04, 1.0, n); D1, D2 = [x.ravel() for x in np.meshgrid(g, g)]
    lo, hi = np.zeros_like(D1), np.full_like(D1, 1.0)
    for _ in range(22):                     # bisection on delta for the required j
        mid = (lo + hi)/2; jj, _ = jr(m, D1, D2, mid)
        lo, hi = np.where(jj < j, mid, lo), np.where(jj < j, hi, mid)
    jj, r = jr(m, D1, D2, (lo+hi)/2)
    ok = np.abs(jj - j) < 2e-3*max(j, 0.02)
    k = np.argmin(np.where(ok, r, np.inf))
    return r[k], D1[k], D2[k], (lo[k]+hi[k])/2

def case(name, vrms, n, vo=38.0, ibat=1.55, L_sec=6e-6, fs=100e3, pts=24):
    vm = vrms*np.sqrt(2); vb = n*vo; zb = 2*np.pi*fs*L_sec*n*n; ib = vb/zb
    P = ibat*vo; im = 2*P/vm; jm = im/ib; M = vm/vb
    ang = (np.arange(pts) + 0.5) * np.pi/pts          # half line cycle
    rs, rt, rows = [], [], []
    for a in ang:
        m, j = M*np.sin(a), jm*np.sin(a)
        _, r_s = jr(np.array(m), np.array([1.0]), np.array([1.0]), np.array([sps_delta(j)]))
        r_t, d1, d2, dl = tps_min(m, j)
        rs.append(r_s[0]); rt.append(r_t); rows.append((float(np.degrees(a)), float(m), float(j), float(r_s[0]), float(r_t), float(d1), float(d2), float(dl)))
    rs, rt = np.array(rs), np.array(rt)
    rms_s = np.sqrt(np.mean(rs**2))*ib; rms_t = np.sqrt(np.mean(rt**2))*ib
    out = dict(case=name, Vrms=vrms, n=n, M_crest=round(M, 3), j_crest=round(jm, 4), Ibase_A=round(ib, 3),
               rms_SPS_A_primary=round(rms_s, 3), rms_TPS_A_primary=round(rms_t, 3),
               rms_SPS_A_secondary=round(rms_s*n, 3), rms_TPS_A_secondary=round(rms_t*n, 3),
               rms_reduction_pct=round(100*(1-rms_t/rms_s), 1), conduction_loss_reduction_pct=round(100*(1-(rms_t/rms_s)**2), 1),
               rows=rows)
    return out

if __name__ == "__main__":
    # spot check against TABLE III, region j < jc1 (m > 1): d1 = m d2, d2 = sqrt(2j/((m-1)pi)), delta = (m-1) d2
    m, j = 1.6, 0.05; d2 = np.sqrt(2*j/((m-1)*np.pi)); d1 = m*d2; dl = (m-1)*d2
    jt, rt = jr(np.array(m), np.array([d1]), np.array([d2]), np.array([dl]))
    rn = tps_min(m, j, n=40)
    print(f"TABLE III check m={m} j={j}: closed form j={jt[0]:.4f} rms={rt[0]:.4f}; numeric min rms={rn[0]:.4f} at d1={rn[1]:.2f} d2={rn[2]:.2f} dl={rn[3]:.3f}")
    res = [case("120 V, 3.25:1 (design)", 120, 3.25), case("60 V, 1:1 (prototype)", 60, 1.0)]
    for r in res:
        print({k: v for k, v in r.items() if k != "rows"})
    json.dump(res, open("sps_vs_tps.json", "w"), indent=1)
