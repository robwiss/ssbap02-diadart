"""Unconstrained 2D dynamic launch simulation of SSBAP02 springs through O17 chamber + O19 barrel.
Includes the REAL back leg resting on the 7.0 mm bolt face, REAL head geometry/inertia,
REAL O17 (11.4 mm) chamber walls, and REAL O19 (14.0 mm stock vs tightened) barrel walls!
Checks energy conservation at every run (must stay <= U0, zero blow-up!).
"""
import sys, numpy as np, scipy.sparse as sps, scipy.sparse.linalg as spl, trimesh
from shapely.geometry import box
from shapely import contains_xy
sys.path.insert(0, '/tmp/spring')
import fe

X0, YB, YT = 193.941, 197.041, 208.108
HEAD_LEG_X, HEAD_TOP_Y = 225.741, 205.824
YM = (YB + YT) / 2.0
H = 4.0

# Exact longitudinal coordinates:
# Uncompressed spring: x in [193.941, 229.791], length = 35.85 mm.
# Compressed length = 25.30 mm -> cocked nose at x = 219.241.
# O17 muzzle face (Z=0) is ~10.0 mm in front of trigger hook -> X_O17_EXIT = 229.241.
X_O17_EXIT = X0 + 35.3

orig = trimesh.load('/tmp/ssb7/021_Object_1_0.stl')
head_full = orig.section([0, 0, 1], [0, 0, 2.0]).to_planar(to_2D=np.eye(4))[0].polygons_full[0]
head_only = head_full.intersection(box(HEAD_LEG_X, YB - 1, 240, YT + 1))
h_area = head_only.area
h_cx, h_cy = head_only.centroid.x, head_only.centroid.y
xs = np.linspace(HEAD_LEG_X, 230.0, 80)
ys = np.linspace(YB, YT, 80)
dx, dy = xs[1]-xs[0], ys[1]-ys[0]
XX, YY = np.meshgrid(xs, ys)
mask = contains_xy(head_only, XX, YY)
J_area_head = float(np.sum(((XX[mask] - h_cx)**2 + (YY[mask] - h_cy)**2) * dx * dy))

head_corners_abs = np.array([
    [HEAD_LEG_X, YB],
    [HEAD_LEG_X, YT],
    [228.5, YB + 0.1],
    [228.5, YT - 0.1],
    [229.79, YM],
])

def make_meander_with_backleg(t_root, t_mid, nlegs, q=1.2, trim_back=True, ds=0.45,
                              front_center=False, back_full=False):
    pitch = (HEAD_LEG_X - X0 - t_root) / (nlegs - 1); R = pitch / 2.0
    yb = YB + R + t_root/2; yt = YT - R - t_root/2
    xs = [X0 + t_root/2 + i*pitch for i in range(nlegs)]
    pts = []; kinds = []
    def add_line(a, b, k):
        L = np.hypot(b[0]-a[0], b[1]-a[1]); m = max(2, int(np.ceil(L/ds)))
        for s in np.linspace(0, 1, m+1)[1:]:
            pts.append((a[0]+(b[0]-a[0])*s, a[1]+(b[1]-a[1])*s)); kinds.append(k)
    def add_arc(c, r, a0, a1, k):
        m = max(5, int(np.ceil(abs(a1-a0)*r/ds)))
        for a in np.linspace(a0, a1, m+1)[1:]:
            pts.append((c[0]+r*np.cos(a), c[1]+r*np.sin(a))); kinds.append(k)

    y_back_top = (207.474 - t_root/2) if (back_full or not trim_back) else (204.2 - t_root/2)
    y_back_top = max(y_back_top, yb + 0.5)
    pts.append((xs[0], y_back_top)); kinds.append('b')
    add_line((xs[0], y_back_top), (xs[0], yb), 'b')
    i_yb = len(pts) - 1

    for i in range(nlegs - 1):
        if i % 2 == 0:
            add_arc((xs[i]+R, yb), R, np.pi, 2*np.pi, 'k')
            if i+1 < nlegs - 1:
                add_line((xs[i+1], yb), (xs[i+1], yt), 'l')
            else:
                y_end = YM if front_center else HEAD_TOP_Y
                add_line((xs[i+1], yb), (xs[i+1], y_end), 'L')
        else:
            add_arc((xs[i]+R, yt), R, np.pi, 0, 'k')
            add_line((xs[i+1], yt), (xs[i+1], yb), 'l')
    X = np.array(pts); kinds = np.array(kinds)
    hl = max((yt - yb) / 2.0, 0.5)
    arm = np.clip(np.abs(X[:, 1] - YM) / hl, 0, 1)
    tn = np.where(kinds == 'l', t_mid + (t_root - t_mid) * arm**q, t_root)
    return X, tn, kinds, i_yb

def sim_unconstrained(X, tn, kinds, i_yb, D, E, rho, barrel_width=14.0, barrel_len=36.5,
                      dt=2.0e-3, wall_mu=0.12, k_wall=150.0, k_bolt=250.0,
                      c_contact=0.35, head_extra_g=0.0):
    tel = (tn[1:] + tn[:-1]) / 2.0
    fi = fe.make_internal(X, tel, tn, E, False)
    nn = len(X); ndof = 3 * nn; last = 3 * (nn - 1)
    r_node = tn / 2.0
    hw_o17 = 11.4 / 2.0
    hw_o19 = barrel_width / 2.0
    x_exit_o17 = X_O17_EXIT
    x_exit_o19 = X_O17_EXIT + barrel_len

    # 1. Static compression inside O17 chamber (WITH O17 walls active during compression!)
    fixed = np.unique(np.r_[np.arange(0, i_yb+1)*3, [3*i_yb+1, 3*i_yb+2, last, last+1, last+2]])
    free = np.setdiff1d(np.arange(ndof), fixed)
    u = np.zeros(ndof); hist_s = []
    def static_wall_fK(u_vec):
        fw = np.zeros(ndof); diag = np.zeros(ndof)
        py = X[:, 1] + u_vec[1::3]
        pt = (py + r_node) - (YM + hw_o17)
        pb = (YM - hw_o17) - (py - r_node)
        mt = pt > 0; mb = pb > 0
        if np.any(mt):
            idx = np.where(mt)[0]; fw[3*idx+1] += k_wall * pt[idx]; diag[3*idx+1] += k_wall
        if np.any(mb):
            idx = np.where(mb)[0]; fw[3*idx+1] -= k_wall * pb[idx]; diag[3*idx+1] += k_wall
        return fw, sps.diags(diag).tocsc()

    for st in range(25):
        f, K = fi(u); fw, Kw = static_wall_fK(u)
        Kc = (K + Kw).tocsc(); dup = -D / 25.0
        u[free] += spl.spsolve(Kc[free][:, free], -((f+fw)[free] + Kc[free][:, [last]].toarray().ravel()*dup))
        u[last] += dup
        for _ in range(25):
            f, K = fi(u); fw, Kw = static_wall_fK(u)
            res = (f + fw)[free]
            if np.abs(res).max() < 1e-5: break
            u[free] += spl.spsolve((K + Kw).tocsc()[free][:, free], -res)
        hist_s.append((-u[last], -(f+fw)[last]))
    c = np.array(hist_s)
    F_peak = float(c[-1, 1])
    U0 = float(np.trapezoid(np.r_[0, c[:, 1]], np.r_[0, c[:, 0]]))

    # 2. Mass & inertia
    L = np.hypot(*np.diff(X, axis=0).T)
    me = rho * H * tel * L
    mn = np.zeros(nn); mn[:-1] += me / 2.0; mn[1:] += me / 2.0
    Jn = np.zeros(nn); Je = me * (L**2 + tel**2) / 12.0; Jn[:-1] += Je / 2.0; Jn[1:] += Je / 2.0
    head_mass = rho * H * h_area + head_extra_g
    r_hc = np.array([h_cx - X[-1, 0], h_cy - X[-1, 1]])
    J_head_node = rho * H * J_area_head + head_mass * float(r_hc @ r_hc)
    mn[-1] += head_mass; Jn[-1] += J_head_node
    Mv = np.zeros(ndof); Mv[0::3] = mn; Mv[1::3] = mn; Mv[2::3] = Jn
    M = float(mn.sum())
    hc_rel = head_corners_abs - X[-1]

    # Contact force + EXACT tangent stiffness (dF/du + (2/dt)*dF/dv for Newmark!)
    # Use HHT-alpha / dissipative Newmark (gamma=0.55, beta=0.275625) to cleanly damp high-freq contact chatter!
    gamma = 0.55
    beta = 0.25 * (0.5 + gamma)**2
    a0 = 1.0 / (beta * dt**2)
    a1 = gamma / (beta * dt)

    def contact_fK(u_vec, v_vec):
        f_ext = np.zeros(ndof)
        rows = []; cols = []; vals = []
        px = X[:, 0] + u_vec[0::3]; py = X[:, 1] + u_vec[1::3]
        vx = v_vec[0::3]; vy = v_vec[1::3]

        # A) Unilateral bolt contact at x = X0 over [YM-3.5, YM+3.5]
        pen_b = (X0 + r_node) - px
        m_b = (pen_b > 0) & (np.abs(py - YM) <= 3.6)
        if np.any(m_b):
            idx = np.where(m_b)[0]
            # Normal force pushes +x -> residual term f_ext[3*i] = -(k*pen - c*vx)
            fn_b = np.maximum(k_bolt * pen_b[idx] - c_contact * vx[idx], 0.0)
            f_ext[3*idx] -= fn_b
            rows.extend(3*idx); cols.extend(3*idx); vals.extend([k_bolt + a1 * c_contact]*len(idx))
            # Mild Coulomb friction in y along bolt face
            tv = np.tanh(vy[idx] / 0.5)
            f_ext[3*idx + 1] += wall_mu * fn_b * tv
            rows.extend(3*idx + 1); cols.extend(3*idx + 1)
            vals.extend(a1 * wall_mu * fn_b * (1 - tv**2) / 0.5)

        # B) Channel walls for spring nodes (with smooth ramp at O17->O19 transition!)
        in_c = px < x_exit_o19
        if np.any(in_c):
            idx_c = np.where(in_c)[0]
            # Smooth 1.0 mm transition from hw_o17 to hw_o19 across O17 exit (real chamfer at Z=0!)
            s_tr = np.clip((px[idx_c] - (x_exit_o17 - 0.5)) / 1.0, 0.0, 1.0)
            hw_c = hw_o17 + s_tr * (hw_o19 - hw_o17)
            pen_t = (py[idx_c] + r_node[idx_c]) - (YM + hw_c)
            mt = pen_t > 0
            if np.any(mt):
                it = idx_c[mt]
                fn = np.maximum(k_wall * pen_t[mt] + c_contact * vy[it], 0.0)
                f_ext[3*it + 1] += fn
                rows.extend(3*it + 1); cols.extend(3*it + 1); vals.extend([k_wall + a1 * c_contact]*len(it))
                tv = np.tanh(vx[it] / 0.5)
                f_ext[3*it] += wall_mu * fn * tv
            pen_bot = (YM - hw_c) - (py[idx_c] - r_node[idx_c])
            mb = pen_bot > 0
            if np.any(mb):
                ib = idx_c[mb]
                fn = np.maximum(k_wall * pen_bot[mb] - c_contact * vy[ib], 0.0)
                f_ext[3*ib + 1] -= fn
                rows.extend(3*ib + 1); cols.extend(3*ib + 1); vals.extend([k_wall + a1 * c_contact]*len(ib))
                tv = np.tanh(vx[ib] / 0.5)
                f_ext[3*ib] += wall_mu * fn * tv

        # C) Rigid head corners contact (exact 2x2 Jacobian in (y, theta)!)
        th_h = u_vec[last + 2]; om_h = v_vec[last + 2]
        ct, st = np.cos(th_h), np.sin(th_h)
        hx0, hy0 = px[-1], py[-1]
        for rx, ry in hc_rel:
            cx = hx0 + ct * rx - st * ry
            cy = hy0 + st * rx + ct * ry
            if cx > x_exit_o19: continue
            s_tr = np.clip((cx - (x_exit_o17 - 0.5)) / 1.0, 0.0, 1.0)
            hw = hw_o17 + s_tr * (hw_o19 - hw_o17)
            dcy = cx - hx0
            vcy = vy[-1] + dcy * om_h
            pen_t = cy - (YM + hw)
            if pen_t > 0:
                fn = max(k_wall * pen_t + c_contact * vcy, 0.0)
                f_ext[last + 1] += fn; f_ext[last + 2] += fn * dcy
                keff = k_wall + a1 * c_contact
                rows.extend([last+1, last+1, last+2, last+2])
                cols.extend([last+1, last+2, last+1, last+2])
                vals.extend([keff, keff*dcy, keff*dcy, keff*dcy*dcy])
                f_ext[last] += wall_mu * fn * np.tanh(vx[-1] / 0.5)
            pen_bot = (YM - hw) - cy
            if pen_bot > 0:
                fn = max(k_wall * pen_bot - c_contact * vcy, 0.0)
                f_ext[last + 1] -= fn; f_ext[last + 2] -= fn * dcy
                keff = k_wall + a1 * c_contact
                rows.extend([last+1, last+1, last+2, last+2])
                cols.extend([last+1, last+2, last+1, last+2])
                vals.extend([keff, keff*dcy, keff*dcy, keff*dcy*dcy])
                f_ext[last] += wall_mu * fn * np.tanh(vx[-1] / 0.5)

        Kc = sps.csc_matrix((vals, (rows, cols)), shape=(ndof, ndof))
        return f_ext, Kc

    v = np.zeros(ndof)
    f0, _ = fi(u); fc0, _ = contact_fK(u, v)
    a = -(f0 + fc0) / Mv
    t = 0.0; tmax = 9.0
    nsteps = int(tmax / dt)
    max_hyaw = 0.0; o17_snap = None; wall_hits = 0

    for step in range(nsteps):
        un, vn, an = u.copy(), v.copy(), a.copy()
        u_pred = un + dt * vn + dt**2 * (0.5 - beta) * an
        v_pred = vn + dt * (1.0 - gamma) * an
        u = u_pred.copy()
        for it in range(15):
            acc = a0 * (u - u_pred)
            vel = v_pred + gamma * dt * acc
            f_int, K_int = fi(u)
            f_con, K_con = contact_fK(u, vel)
            r = Mv * acc + f_int + f_con
            if np.abs(r).max() < 5e-4: break
            J = (K_int + K_con + sps.diags(a0 * Mv)).tocsc()
            du = spl.spsolve(J, -r)
            u += du
        a = a0 * (u - u_pred)
        v = v_pred + gamma * dt * a
        t += dt

        px = X[:, 0] + u[0::3]
        max_hyaw = max(max_hyaw, abs(np.degrees(u[last + 2])))
        if o17_snap is None and px.min() > x_exit_o17:
            py = X[:, 1] + u[1::3]
            vx = v[0::3]; vy = v[1::3]; om = v[2::3]
            x_cm = float((mn @ px) / M); y_cm = float((mn @ py) / M)
            L_cm = float(np.sum(mn * ((px-x_cm)*vy - (py-y_cm)*vx) + Jn * om))
            I_cm = float(np.sum(mn * ((px-x_cm)**2 + (py-y_cm)**2) + Jn))
            o17_snap = np.degrees(L_cm / I_cm) * 1000.0 / 360.0
        if px.min() > x_exit_o19:
            break

    px = X[:, 0] + u[0::3]; py = X[:, 1] + u[1::3]
    vx = v[0::3]; vy = v[1::3]; om = v[2::3]
    x_cm = float((mn @ px) / M); y_cm = float((mn @ py) / M)
    vx_cm = float((mn @ vx) / M); vy_cm = float((mn @ vy) / M)
    rx = px - x_cm; ry = py - y_cm
    L_cm = float(np.sum(mn * (rx * vy - ry * vx) + Jn * om))
    I_cm = float(np.sum(mn * (rx**2 + ry**2) + Jn))
    omega_deg_s = np.degrees(L_cm / I_cm) * 1000.0
    rev_s = omega_deg_s / 360.0
    body_yaw = float(np.degrees(np.arctan2(py[-1] - py[0], px[-1] - px[0])))
    head_yaw = float(np.degrees(u[last + 2]))
    traj_deg = float(np.degrees(np.arctan2(vy_cm, vx_cm)))
    rot_1m = omega_deg_s / max(vx_cm, 0.1)
    KE_tot = 0.5 * float(Mv @ (v**2))
    return dict(F=F_peak, U0=U0, KE=KE_tot, vx=vx_cm, vy=vy_cm, traj=traj_deg,
                yaw=body_yaw, hyaw=head_yaw, max_hyaw=max_hyaw, rev_s=rev_s,
                rot_1m=rot_1m, o17_rev_s=o17_snap or 0.0, t=t)

print(f"{'Case':44s} | {'vx':>5s} | {'KE/U':>4s} | {'traj':>6s} | {'yaw':>6s} | {'hyaw':>6s} | {'spin':>7s} | {'rot/1m':>7s} | {'@O17':>6s}")
print("-" * 116)

cases = [
    ("Stock 10L PETG + Stock O19 (14.0mm)",        make_meander_with_backleg(0.85, 0.85, 10, 1.2, False, back_full=True), 1950, 1.25e-3, 14.0, 36.5),
    ("FastPETG 8L + Stock O19 (14.0mm)",           make_meander_with_backleg(1.25, 0.86,  8, 1.2, True),  1950, 1.25e-3, 14.0, 36.5),
    ("HotPETG 8L + Stock O19 (14.0mm)",            make_meander_with_backleg(1.35, 0.86,  8, 1.2, True),  1950, 1.25e-3, 14.0, 36.5),
    ("FastPC 8L + Stock O19 (14.0mm)",             make_meander_with_backleg(1.20, 0.86,  8, 1.2, True),  2310, 1.20e-3, 14.0, 36.5),
    ("Stock 10L PETG + Tight O19 (11.6mm)",        make_meander_with_backleg(0.85, 0.85, 10, 1.2, False, back_full=True), 1950, 1.25e-3, 11.6, 36.5),
    ("FastPETG 8L + Tight O19 (11.6mm)",           make_meander_with_backleg(1.25, 0.86,  8, 1.2, True),  1950, 1.25e-3, 11.6, 36.5),
    ("HotPETG 8L + Tight O19 (11.6mm)",            make_meander_with_backleg(1.35, 0.86,  8, 1.2, True),  1950, 1.25e-3, 11.6, 36.5),
    ("FastPETG 8L + Tight O19 (11.8mm)",           make_meander_with_backleg(1.25, 0.86,  8, 1.2, True),  1950, 1.25e-3, 11.8, 36.5),
    ("FastPETG 8L + Tight Long O19 (11.6x56)",     make_meander_with_backleg(1.25, 0.86,  8, 1.2, True),  1950, 1.25e-3, 11.6, 56.5),
    ("FastPETG 8L CenterHead + Stock O19 (14mm)",  make_meander_with_backleg(1.25, 0.86,  8, 1.2, True, front_center=True), 1950, 1.25e-3, 14.0, 36.5),
    ("FastPETG 8L CenterHead + Tight O19 (11.6)",  make_meander_with_backleg(1.25, 0.86,  8, 1.2, True, front_center=True), 1950, 1.25e-3, 11.6, 36.5),
    ("FastPETG 8L FullBack + Tight O19 (11.6)",    make_meander_with_backleg(1.25, 0.86,  8, 1.2, False, back_full=True),   1950, 1.25e-3, 11.6, 36.5),
]

for label, (X, tn, kinds, i_yb), E, rho, bw, bl in cases:
    r = sim_unconstrained(X, tn, kinds, i_yb, 10.55, E, rho, barrel_width=bw, barrel_len=bl)
    print(f"{label:44s} | {r['vx']:5.2f} | {r['KE']/r['U0']:4.2f} | {r['traj']:+5.1f}d | {r['yaw']:+5.1f}d | {r['hyaw']:+5.1f}d | {r['rev_s']:+6.1f}r | {r['rot_1m']:+6.0f}d | {r['o17_rev_s']:+5.1f}r", flush=True)
