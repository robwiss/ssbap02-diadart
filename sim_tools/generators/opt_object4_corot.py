"""Exact nonlinear corotational beam FEA (/tmp/spring/fe.py) for Object_4 (trigger return spring)
against analytic O17 rear wall (Z <= 31.5), O17 ceiling (Y <= 152.5), and the exact rotating
Object_2 trigger back face! Zero polygon-normal-flip artifacts, runs all candidates in < 3 seconds!
"""
import sys, pickle, numpy as np, scipy.sparse as sps, scipy.sparse.linalg as spl
from shapely.geometry import LineString
from scipy.spatial import cKDTree
sys.path.insert(0, '/tmp/spring')
sys.path.insert(0, '/tmp/ChamberTriggerMap')
import fe, tspring

# Measure exact straight line of Object_2 trigger back face at th = 295.2 deg (in O17 Z-Y frame)
# Look at obj4_free_placed.png: rear face of trigger above notch (Y=141.3..149.5) and below notch (Y=135..139.7)
# Let's extract exact line points on Object_2 rear face at th = 295.2 deg, then rotate rigidly for any th!
tp0 = tspring.trigger_poly(295.2)
P_PIN = tspring.P_PIN
# Sample exact rear-face Z along Y = 136..149.5 (excluding the notch 139.7..141.3)
ys_s = np.r_[np.linspace(135.5, 139.4, 8), np.linspace(141.6, 148.5, 12)]
zs_s = [LineString([(15, y), (30, y)]).intersection(tp0).bounds[2] for y in ys_s]
# Fit exact line Z = a + b*Y for the trigger rear contact face at rest (295.2 deg)
slope, intercept = np.polyfit(ys_s, zs_s, 1)
pA0 = np.array([intercept + slope * 135.5, 135.5])
pB0 = np.array([intercept + slope * 149.0, 149.0])
# Check fit residuals
res_fit = np.max(np.abs(np.array(zs_s) - (intercept + slope * ys_s)))
print(f"Trigger rear face line at 295.2deg: pA={pA0.round(2)} -> pB={pB0.round(2)} (max err={res_fit:.3f} mm)")

def trig_line(th_deg):
    """Exact rotated trigger back-face line (point pA, unit outward normal n_hat pointing +Z into spring)."""
    dth = np.radians(th_deg - 295.2)
    c, s = np.cos(dth), np.sin(dth)
    R = np.array([[c, -s], [s, c]])
    pA = (pA0 - P_PIN) @ R.T + P_PIN
    pB = (pB0 - P_PIN) @ R.T + P_PIN
    d = pB - pA; d /= np.linalg.norm(d)
    # Outward normal pointing +Z (right, into spring): (+d_y, -d_x)
    n = np.array([d[1], -d[0]])
    if n[0] < 0: n = -n
    return pA, n

def solve_o4_corot(p, th_list=(295.2, 302.7, 307.0), E=1950.0):
    """Nonlinear corotational beam FEA of the 3-leg Object_4 main chain!
    - Rear stub root (closest node on rear leg to ystub1=147.0) is anchored in Y and Z <= 31.5 - t/2.
    - Unilateral rear wall: x <= 31.5 - t/2.
    - Unilateral ceiling: y <= 152.5 - t/2.
    - Unilateral rotating trigger back face: (pos - pA) . n >= t/2 (for front-leg nodes, i.e. first leg!).
    """
    mainpts, s1, s2 = tspring.spring(p, ds=0.35)
    X = mainpts
    nn = len(X); t = p['t']; b = p.get('b', 3.8); h = t / 2.0
    tn = np.full(nn, t); tel = np.full(nn - 1, t)
    # fe.make_internal uses H=4.0 hardcoded! Let's scale E by (b / 4.0) so EA & EI match width b EXACTLY!
    # Wait: check fe.H! Let's scale E_eff = E * (b / fe.H) so force/torque are exact for width b,
    # while true stress = (sigma_fe * (E / E_eff))? Even better: compute true stress directly from beam curvature & strain!
    E_eff = E * (b / fe.H)
    fi = fe.make_internal(X, tel, tn, E_eff, False)

    # Identify rear stub root node (on rear leg, closest to (zr, ystub1)) and front leg nodes (first leg!)
    zr = p['zr']; zf = p['zf']
    i_rear_stub = int(np.argmin(np.hypot(X[:, 0] - zr, X[:, 1] - p['ystub1'])))
    # Also pin rear stub rotation/y gently (it sits inside the 1.6 mm tall rear O17 notch!)
    is_front_leg = X[:, 0] < (zf + 0.8)  # front leg + bottom foot corner
    kpen = 5e3

    u = np.zeros(3 * nn)
    # Start with rigid shift so front leg is clear of trigger at 295.2
    pA_0, n_0 = trig_line(th_list[0])
    # Compute initial penetration into trigger at th_list[0]
    pen0 = np.max(h - ((X[is_front_leg] - pA_0) @ n_0))
    n_steps_init = max(3, int(np.ceil(max(0.0, pen0) / 0.25)) + 1)

    def solve_at(z_wall, pA, n_hat, u_init):
        uc = u_init.copy()
        for it in range(40):
            f, K = fi(uc)
            pos = X + uc.reshape(-1, 3)[:, :2]
            rows = []; cols = []; vals = []
            # 1) Pin rear stub root in Y (inside O17 rear notch Y=146.2..147.8) and prevent +Z past wall
            dy_s = pos[i_rear_stub, 1] - p['ystub1']
            f[3*i_rear_stub + 1] += 2e3 * dy_s
            rows.append(3*i_rear_stub+1); cols.append(3*i_rear_stub+1); vals.append(2e3)
            # 2) Unilateral rear wall: pos_x + h <= z_wall
            pen_w = (pos[:, 0] + h) - z_wall
            mw = pen_w > 0
            if np.any(mw):
                iw = np.where(mw)[0]
                f[3*iw] += kpen * pen_w[iw]
                rows.extend(3*iw); cols.extend(3*iw); vals.extend([kpen]*len(iw))
            # 3) Unilateral ceiling: pos_y + h <= 152.5
            pen_c = (pos[:, 1] + h) - 152.5
            mc = pen_c > 0
            if np.any(mc):
                ic = np.where(mc)[0]
                f[3*ic + 1] += kpen * pen_c[ic]
                rows.extend(3*ic+1); cols.extend(3*ic+1); vals.extend([kpen]*len(ic))
            # 4) Unilateral trigger back face on front leg: (pos - pA).n >= h
            # Wait: also allow top of front leg up to Y=149 to contact trigger!
            dist_t = (pos - pA) @ n_hat
            pen_t = h - dist_t
            mt = (pen_t > 0) & (pos[:, 1] < 149.8) & (pos[:, 0] < p['zm'] - 0.3)
            torq = 0.0; f_trig = np.zeros(2)
            if np.any(mt):
                idx = np.where(mt)[0]
                # Force ON spring is +kpen * pen_t * n_hat => residual term in f_int - f_ext = 0 is -kpen * pen_t * n_hat!
                # Check: moving +n_hat decreases pen_t -> d(-kpen*(h - pos.n)*n)/d(pos) = +kpen * n n^T!
                Kn = kpen * np.outer(n_hat, n_hat)
                for i in idx:
                    fv = kpen * pen_t[i] * n_hat  # force ON spring
                    f[3*i] -= fv[0]; f[3*i+1] -= fv[1]
                    rows.extend([3*i, 3*i, 3*i+1, 3*i+1])
                    cols.extend([3*i, 3*i+1, 3*i, 3*i+1])
                    vals.extend([Kn[0,0], Kn[0,1], Kn[1,0], Kn[1,1]])
                    # Force ON trigger = -fv!
                    Ft = -fv
                    f_trig += fv  # +Z force on spring = magnitude of push on trigger!
                    r = pos[i] - P_PIN
                    # Torque on trigger: r x Ft (negative = CW = hook UP!)
                    torq += r[0] * Ft[1] - r[1] * Ft[0]
            if np.abs(f).max() < 1e-4:
                break
            Kt = (K + sps.csc_matrix((vals, (rows, cols)), shape=(3*nn, 3*nn)) + sps.diags(np.full(3*nn, 1e-5))).tocsc()
            du = spl.spsolve(Kt, -f)
            # Line damping if large step
            scale = min(1.0, 0.5 / max(np.abs(du[0::3]).max(), np.abs(du[1::3]).max(), 1e-6))
            uc += scale * du
        # Compute exact outer-fiber bending + axial stress (MPa) from corotational kinematics!
        U = uc.reshape(-1, 3)
        dX = np.diff(X, axis=0); L0 = np.hypot(*dX.T); b0 = np.arctan2(dX[:, 1], dX[:, 0])
        dx = dX + U[1:, :2] - U[:-1, :2]; L = np.hypot(*dx.T)
        db = (np.arctan2(dx[:, 1], dx[:, 0]) - b0 + np.pi) % (2*np.pi) - np.pi
        t1 = U[:-1, 2] - db; t2 = U[1:, 2] - db
        eps0 = (L - L0) / L0
        kap1 = (4*t1 + 2*t2) / L0; kap2 = -(2*t1 + 4*t2) / L0
        eps_max = float(np.maximum(np.abs(eps0) + np.abs(kap1)*h, np.abs(eps0) + np.abs(kap2)*h).max())
        smax = E * eps_max  # true linear-elastic outer-fiber stress (MPa)
        # Min leg-to-leg gap (excluding same-bend nodes within 4 mm arc length)
        pos = X + U[:, :2]
        s_arc = np.r_[0, np.cumsum(L0)]
        pr = cKDTree(pos).query_pairs(t + 2.0, output_type='ndarray')
        gap = 2.0
        if len(pr):
            pr = pr[np.abs(s_arc[pr[:, 0]] - s_arc[pr[:, 1]]) > 5.5]
            if len(pr):
                gap = float((np.hypot(*(pos[pr[:, 0]] - pos[pr[:, 1]]).T) - t).min())
        return dict(u=uc, pos=pos, torque=-torq, F_push=f_trig[0], smax=smax, eps_pct=100*eps_max, gap=gap)

    # Ramp trigger from clear (-pen0-0.2) to 0.0 at th_list[0]
    for s in np.linspace(max(0.0, pen0) + 0.1, 0.0, n_steps_init):
        res = solve_at(31.5, pA_0 - s * n_0, n_0, u)
        u = res['u']
    out = {th_list[0]: res}
    th_prev = th_list[0]
    for th in th_list[1:]:
        for th_s in np.linspace(th_prev, th, max(2, int(np.ceil((th - th_prev)/1.5)) + 1))[1:]:
            pA, n_hat = trig_line(th_s)
            res = solve_at(31.5, pA, n_hat, u)
            u = res['u']
        out[th] = res; th_prev = th
    return out

def make_o4(t=1.35, front_face=23.0, ytop=148.0, ybot=139.4, b=3.8):
    L2 = min(2.3, max(1.6, front_face - 21.0))
    return tspring.design(t=t, front_face=front_face, L1=1.85, L2=L2, ts1=1.3, ts2=1.04,
                          ytop=ytop, ybot=ybot, ystub1=147.0, ystub2=140.47,
                          yhook=151.5, ch=1.2, zfoot_end=27.23, yfoot=135.77, zhook_end=28.13, b=b, chf=0.47)

print(f"\n{'Candidate (PETG E=1950 MPa)':42s} | {'T_rest':>6s} | {'F_rest':>5s} | {'s_rest':>6s} | {'T_303':>6s} | {'s_303':>6s} | {'g303':>5s} | {'T_307':>6s} | {'s_307':>6s} | {'g307':>5s}")
print("-" * 120)

p_base, _ = pickle.load(open('/tmp/ChamberTriggerMap/new_sweep_L32.pkl', 'rb'))
cands = [("CURRENT Plate 5 (t=1.20 ff=24.0 b=3.8)", p_base)]

for t, ff, ytop, ybot, b in [
    (1.25, 22.8, 148.0, 139.4, 3.8),
    (1.30, 22.6, 148.0, 139.4, 3.8),
    (1.30, 22.2, 148.0, 139.4, 3.8),
    (1.35, 22.8, 148.0, 139.4, 3.8),
    (1.35, 22.4, 148.0, 139.4, 3.8),
    (1.35, 22.0, 148.0, 139.4, 3.8),
    (1.40, 22.6, 148.0, 139.4, 3.8),
    (1.40, 22.2, 148.0, 139.4, 3.8),
    (1.45, 22.6, 148.0, 139.4, 3.8),
    (1.30, 22.4, 148.0, 139.4, 4.6),
    (1.35, 22.4, 148.0, 139.4, 4.6),
    (1.35, 22.0, 148.0, 139.4, 4.6),
    (1.40, 22.4, 148.0, 139.4, 4.6),
    (1.40, 22.0, 148.0, 139.4, 4.6),
]:
    cands.append((f"t={t:.2f} ff={ff:.1f} [{ybot:.1f}..{ytop:.1f}] b={b:.1f}", make_o4(t, ff, ytop, ybot, b)))

for lbl, p in cands:
    res = solve_o4_corot(p)
    r0, r1, r2 = res[295.2], res[302.7], res[307.0]
    print(f"{lbl:42s} | {r0['torque']:6.1f} | {r0['F_push']:5.2f} | {r0['smax']:6.1f} | {r1['torque']:6.1f} | {r1['smax']:6.1f} | {r1['gap']:+5.2f} | {r2['torque']:6.1f} | {r2['smax']:6.1f} | {r2['gap']:+5.2f}")
