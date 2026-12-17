"""Python mirror of dual_band_wilkinson.m (used to generate report figures
when MATLAB is not available) + microstrip dimension synthesis for HFSS."""
import json, numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

f1, f2, Z0 = 1e9, 2e9, 50.0
th1 = np.pi / (1 + f2 / f1)
z1 = np.sqrt(2) / np.tan(th1)
zs = {"short": np.sqrt(2) / (np.tan(th1) * (np.tan(th1) ** 2 - 1)),
      "open": np.tan(2 * th1) ** 2 / (np.sqrt(2) * np.tan(th1))}
ths = {"short": th1, "open": 2 * th1}

def bstub(typ, f):
    t = ths[typ] * f / f1
    return -1 / (np.tan(t) * zs[typ]) if typ == "short" else np.tan(t) / zs[typ]

def s_eo(typ, f):
    t = th1 * f / f1; bs = bstub(typ, f)
    Tl = np.array([[np.cos(t), 1j * z1 * np.sin(t)], [1j * np.sin(t) / z1, np.cos(t)]])
    M = Tl @ np.array([[1, 0], [1j * bs, 1]]) @ Tl
    A, B, C, D = M.ravel(); R1, R2 = 2, 1
    den = A * R2 + B + C * R1 * R2 + D * R1
    S11e = (A * R2 + B - C * R1 * R2 - D * R1) / den
    S21e = 2 * np.sqrt(R1 * R2) / den
    S22e = (-A * R2 + B - C * R1 * R2 + D * R1) / den
    y = -1j / (np.tan(t) * z1) + 1j * bs
    y = (1 / z1) * (y + 1j * np.tan(t) / z1) / (1 / z1 + 1j * y * np.tan(t))
    yin = y + 1
    S22o = (1 - yin) / (1 + yin)
    return np.array([S11e, S21e / np.sqrt(2), (S22e + S22o) / 2, (S22e - S22o) / 2])

def s_nodal(typ, f, full=False):
    t = th1 * f / f1; bs = bstub(typ, f)
    Y = np.zeros((5, 5), complex)
    y11 = -1j / (z1 * np.tan(t)); y12 = 1j / (z1 * np.sin(t))
    for a, b in [(0, 3), (3, 1), (0, 4), (4, 2)]:
        Y[a, a] += y11; Y[b, b] += y11; Y[a, b] += y12; Y[b, a] += y12
    Y[3, 3] += 1j * bs; Y[4, 4] += 1j * bs
    g = 0.5
    Y[1, 1] += g; Y[2, 2] += g; Y[1, 2] -= g; Y[2, 1] -= g
    Yp = Y[:3, :3] - Y[:3, 3:] @ np.linalg.solve(Y[3:, 3:], Y[3:, :3])
    Sp = np.linalg.solve(np.eye(3) + Yp, np.eye(3) - Yp)
    return Sp if full else np.array([Sp[0, 0], Sp[1, 0], Sp[1, 1], Sp[1, 2]])

f = np.linspace(0.1e9, 3.5e9, 3401)
out = {"design": {"theta1_deg": th1 * 180 / np.pi, "Z1": z1 * Z0,
                  "Zs_short": zs["short"] * Z0, "ths_short_deg": ths["short"] * 180 / np.pi,
                  "Zs_open": zs["open"] * Z0, "ths_open_deg": ths["open"] * 180 / np.pi, "R": 2 * Z0}}
S = {}
for typ in ("short", "open"):
    eo = np.array([s_eo(typ, x) for x in f]).T
    nd = np.array([s_nodal(typ, x) for x in f]).T
    good = np.all(np.isfinite(eo), 0)
    S[typ] = nd
    out[typ] = {"max_eo_minus_nodal": float(np.max(np.abs(eo[:, good] - nd[:, good])))}
    for fx in (f1, f2):
        Sm = s_nodal(typ, fx, full=True)
        out[typ][f"{fx/1e9:.0f}GHz_dB"] = (20 * np.log10(np.abs([Sm[0, 0], Sm[1, 0], Sm[1, 1], Sm[1, 2]]) + 1e-15)).round(2).tolist()
        out[typ][f"{fx/1e9:.0f}GHz_Smatrix"] = [[f"{abs(v):.4f}<{np.angle(v,deg=True):.1f}" for v in r] for r in Sm]
    d = 20 * np.log10(np.abs(nd))
    ok = np.all(d[[0, 2, 3]] < -15, 0)
    edges = f[np.where(np.diff(ok.astype(int)) != 0)[0]] / 1e9
    out[typ]["15dB_edges_GHz"] = edges.round(3).tolist()

# ---------------- plots ----------------
lab = ["|S11|", "|S21| = |S31|", "|S22| = |S33|", "|S23|"]
for typ in ("short", "open"):
    plt.figure(figsize=(6.4, 4.2))
    d = 20 * np.log10(np.abs(S[typ]))
    for m, st in enumerate(["-", "-", "--", "-."]):
        plt.plot(f / 1e9, d[m], st, lw=1.6, label=lab[m])
    for fx in (1, 2): plt.axvline(fx, color="k", ls=":", lw=0.8)
    plt.xlim(0.5, 2.5); plt.ylim(-40, 0); plt.grid(alpha=.4)
    plt.xlabel("Frequency (GHz)"); plt.ylabel("|S| (dB)")
    plt.title(f"Lossless model, {typ}-circuited stubs"); plt.legend(loc="lower left")
    plt.tight_layout(); plt.savefig(f"../report/figs/s_{typ}.png", dpi=200); plt.close()

plt.figure(figsize=(6.4, 3.6))
for typ in ("short", "open"):
    plt.plot(f / 1e9, np.angle(S[typ][1], deg=True), lw=1.5, label=f"{typ} stub")
for fx in (1, 2): plt.axvline(fx, color="k", ls=":", lw=0.8)
plt.xlim(0.5, 2.5); plt.grid(alpha=.4); plt.xlabel("Frequency (GHz)"); plt.ylabel("∠S21 (deg)")
plt.legend(); plt.tight_layout(); plt.savefig("../report/figs/phase.png", dpi=200); plt.close()

# design chart: z1, zs vs band ratio (paper Fig. 3)
n = np.linspace(1.2, 2.9, 300); t = np.pi / (1 + n)
plt.figure(figsize=(6.4, 3.8))
plt.plot(n, np.sqrt(2) / np.tan(t), label="z1 (line)")
plt.plot(n, np.sqrt(2) / (np.tan(t) * (np.tan(t) ** 2 - 1)), label="zs (short stub)")
plt.plot(n, np.tan(2 * t) ** 2 / (np.sqrt(2) * np.tan(t)), label="zs (open stub)")
plt.axhspan(0.4, 2, color="g", alpha=.08, label="realisable 0.4–2")
plt.ylim(0, 4); plt.grid(alpha=.4); plt.xlabel("Band ratio f2/f1"); plt.ylabel("Normalised impedance")
plt.legend(); plt.tight_layout(); plt.savefig("../report/figs/design_chart.png", dpi=200); plt.close()

# ---------------- microstrip synthesis (Hammerstad-Jensen) ----------------
er, h = 3.55, 0.813  # Rogers RO4003C, 32 mil (lossless: tan d = 0, PEC)
def z_ms(w):
    u = w / h
    ee = (er + 1) / 2 + (er - 1) / 2 / np.sqrt(1 + 12 / u)
    z = 60 / np.sqrt(ee) * np.log(8 / u + u / 4) if u <= 1 else \
        120 * np.pi / (np.sqrt(ee) * (u + 1.393 + 0.667 * np.log(u + 1.444)))
    return z, ee
def width(Z):
    lo, hi = 0.01, 30.0
    for _ in range(100):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if z_ms(m)[0] > Z else (lo, m)
    return m
ms = {}
for name, Z, deg in [("Z0 feed", Z0, None), ("Z1 line", z1 * Z0, 60),
                     ("Short stub", zs["short"] * Z0, 60), ("Open stub", zs["open"] * Z0, 120)]:
    w = width(Z); ee = z_ms(w)[1]; lg = 3e8 / (f1 * np.sqrt(ee)) * 1e3
    ms[name] = {"Z": round(Z, 2), "W_mm": round(w, 3), "eeff": round(ee, 3),
                "L_mm": None if deg is None else round(lg * deg / 360, 2)}
out["microstrip"] = {"er": er, "h_mm": h, "lines": ms}
json.dump(out, open("results.json", "w"), indent=1)
print(json.dumps(out, indent=1))
