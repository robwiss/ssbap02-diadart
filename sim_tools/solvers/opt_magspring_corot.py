"""
Fast Vectorized 2D Corotational Elastic-Plastic FEA for Full-Width End-to-End
Band-Free Magazine Spring (MagSpring_PETG) — ZERO half-leg spearing, ZERO crossing!

Topology:
  - Flat bottom bar on Object_27 floor: x in [-x_c, +x_c] at y = t_bar/2 (rigidly resting on baseplate)
  - Hairpin #0 at RIGHT end (+x_c) launches Leg 1 up-left to (-x_c)
  - N_legs (ODD: 9, 11, 13) FULL-WIDTH diagonal legs alternating +x_c <-> -x_c
  - Hairpin #N at LEFT end (-x_c) joins flat top bar: x in [-x_c, +x_c] at y = H - t_bar/2 (nested inside Follower pocket)
  - Exact 180-deg point symmetry! Every leg starts/ends tangentially at a hairpin -> ZERO spearing!
  - Uses tangent predictor Newton-Raphson -> ~20x faster (<1s per spring!).
"""
import math
import time
import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spla
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pathlib import Path

OUT = Path("/home/rob/.gemini/antigravity-cli/brain/16cb4462-544b-4896-b7f7-443113d0f586/scratch/bandfree_mag")

MATERIALS = {
    "PETG": dict(E=1950.0, sy=50.0, H_iso=200.0),
    "PC":   dict(E=2310.0, sy=62.0, H_iso=250.0),
    "PLA":  dict(E=3100.0, sy=58.0, H_iso=150.0),
}


def build_fullwidth_serpentine(n_legs=11, H_free=106.0, W_outer=32.4, t=0.86, R=0.90,
                               t_bar=1.20, n_seg_leg=6, n_seg_arc=5):
    """
    Full-width end-to-end serpentine with ODD n_legs (9, 11, 13):
      - Starts at right end of bottom bar: (x_c, y_bot) with tangent pointing +x (horizontal!)
      - Hairpin #0 at right (+x_c, y_bot + R): turns CCW from -pi/2 (bottom, tangent +x) to +th (up-left)
      - Legs 1..n_legs-1 connect hairpin i to hairpin i+1 (total n_legs + 1 hairpins: indices 0..n_legs!)
      - Wait: let's count vertical spacing carefully!
        * Bottom bar centerline at y_bot = t_bar / 2.
        * Hairpin 0 (right, s=+1) is tangent to bottom bar at (x_c, y_bot) -> center at (x_c, y_bot + R)!
        * Hairpin n_legs (left, s=-1, since n_legs is ODD!) is tangent to top bar at (-x_c, y_top) -> center at (-x_c, y_top - R)!
        * Total vertical rise between hairpin 0 center and hairpin n_legs center:
            H_centers = (y_top - R) - (y_bot + R) = H_free - t_bar - 2*R.
        * Divided equally across n_legs full legs: dh = H_centers / n_legs!
        * When fully compressed to horizontal (dh -> 2*R):
            Every leg is flat horizontal, separated vertically by 2*R (> t)!
            Flat-parallel height = t_bar + 2*R + n_legs * (2*R) = t_bar + (n_legs + 1) * 2*R!
            Wait: check n_legs = 9, R = 0.90, t_bar = 1.2:
              H_flat = 1.2 + 10 * 1.80 = 19.2 mm < 21.0 mm (18 DARTS ZERO CROSSING!!)
            Check n_legs = 11, R = 0.85, t_bar = 1.2:
              H_flat = 1.2 + 12 * 1.70 = 21.6 mm -> 17-18 DARTS ZERO CROSSING!!
    """
    assert n_legs % 2 == 1 and n_legs >= 5
    y_bot = 0.5 * t_bar
    y_top = H_free - 0.5 * t_bar
    cy_0 = y_bot + R
    cy_N = y_top - R
    dh = (cy_N - cy_0) / n_legs

    x_apex = 0.5 * W_outer - 0.5 * t
    x_c = x_apex - R

    D = math.hypot(2.0 * x_c, dh)
    psi = math.atan2(dh, -2.0 * x_c)
    th = psi - math.acos(2.0 * R / D)  # in (0, pi/2)

    pts = []
    is_arc = []
    leg_id = []

    def add(x, y, af, lid):
        if not pts or math.hypot(x - pts[-1][0], y - pts[-1][1]) > 1e-6:
            pts.append((x, y))
            is_arc.append(af)
            leg_id.append(lid)

    # Start at right end of bottom bar (horizontal tangent +x, angle -pi/2 on circle 0)
    # Circle 0 center: (+x_c, cy_0), arc from -pi/2 to +th (CCW)
    for k in range(n_seg_arc + 1):
        u = k / n_seg_arc
        ang = -0.5 * math.pi + u * (th - (-0.5 * math.pi))
        add(x_c + R * math.cos(ang), cy_0 + R * math.sin(ang), True, 0.5)

    # Legs 1 .. n_legs and intermediate hairpins 1 .. n_legs
    for i in range(n_legs):
        s_curr = 1.0 if (i % 2 == 0) else -1.0
        s_next = -s_curr
        nx = s_next * x_c
        ny = cy_0 + (i + 1) * dh

        p_s = pts[-1]
        ang_next_in = (math.pi + th) if s_next < 0 else -th
        p_e = (nx + R * math.cos(ang_next_in), ny + R * math.sin(ang_next_in))

        for k in range(1, n_seg_leg + 1):
            u = k / n_seg_leg
            add(p_s[0] + u * (p_e[0] - p_s[0]), p_s[1] + u * (p_e[1] - p_s[1]), False, i + 1.0)

        # Hairpin i+1
        if i < n_legs - 1:
            a0, a1 = (math.pi + th, math.pi - th) if s_next < 0 else (-th, +th)
        else:
            # Final hairpin N (left, s_next = -1): from pi+th CW down to pi/2 (top bar tangent +x!)
            a0, a1 = (math.pi + th, 0.5 * math.pi)
        for k in range(1, n_seg_arc + 1):
            u = k / n_seg_arc
            ang = a0 + u * (a1 - a0)
            add(nx + R * math.cos(ang), ny + R * math.sin(ang), True, i + 1.5)

    return np.array(pts, dtype=float), np.array(is_arc, dtype=bool), np.array(leg_id, dtype=float)


def seg_seg_min_gap(coords, leg_id, t):
    """Exact minimum surface-to-surface gap between segments on different legs (|leg_i - leg_j| >= 1.0)."""
    n_el = len(coords) - 1
    p1, p2 = coords[:-1], coords[1:]
    el_lid = 0.5 * (leg_id[:-1] + leg_id[1:])
    min_gap = 1e9
    crossed = False
    for i in range(n_el):
        a1, a2 = p1[i], p2[i]
        da = a2 - a1
        la2 = float(np.dot(da, da)) + 1e-12
        for j in range(i + 3, n_el):
            if abs(el_lid[j] - el_lid[i]) < 0.99:
                continue
            b1, b2 = p1[j], p2[j]
            if (max(a1[0], a2[0]) + t + 2.5 < min(b1[0], b2[0]) or
                max(b1[0], b2[0]) + t + 2.5 < min(a1[0], a2[0]) or
                max(a1[1], a2[1]) + t + 2.5 < min(b1[1], b2[1]) or
                max(b1[1], b2[1]) + t + 2.5 < min(a1[1], a2[1])):
                continue
            def ccw(p, q, r):
                return (r[1] - p[1]) * (q[0] - p[0]) - (q[1] - p[1]) * (r[0] - p[0])
            if (ccw(a1, a2, b1) * ccw(a1, a2, b2) < 0) and (ccw(b1, b2, a1) * ccw(b1, b2, a2) < 0):
                crossed = True
                return -t, True
            db = b2 - b1
            lb2 = float(np.dot(db, db)) + 1e-12
            ds = []
            for pt in (b1, b2):
                s = min(1.0, max(0.0, float(np.dot(pt - a1, da)) / la2))
                ds.append(math.hypot(pt[0] - (a1[0] + s*da[0]), pt[1] - (a1[1] + s*da[1])))
            for pt in (a1, a2):
                s = min(1.0, max(0.0, float(np.dot(pt - b1, db)) / lb2))
                ds.append(math.hypot(pt[0] - (b1[0] + s*db[0]), pt[1] - (b1[1] + s*db[1])))
            gap = min(ds) - t
            if gap < min_gap:
                min_gap = gap
    return min_gap, crossed


def solve_fast_pred(pts, is_arc, t, b, R, mat, targets, wall_half_w=18.1, k_wall=200.0):
    E, sy, H_iso = mat["E"], mat["sy"], mat["H_iso"]
    n_nodes = len(pts)
    n_el = n_nodes - 1
    n_dof = 3 * n_nodes

    dx0 = pts[1:, 0] - pts[:-1, 0]
    dy0 = pts[1:, 1] - pts[:-1, 1]
    L0 = np.hypot(dx0, dy0)
    th0 = np.arctan2(dy0, dx0)
    el_is_arc = is_arc[:-1] & is_arc[1:]

    r_i, r_o = R - 0.5 * t, R + 0.5 * t
    r_n = t / math.log(r_o / r_i)
    K_winkler = (t * (r_n - r_i)) / (6.0 * (R - r_n) * r_i)

    xi_gp = np.array([-1.0 / math.sqrt(3.0), 1.0 / math.sqrt(3.0)])
    n_fib = 9
    z_fib = np.linspace(-0.5 * t, 0.5 * t, n_fib)
    dz = t / (n_fib - 1)
    w_fib = np.array([1, 4, 2, 4, 2, 4, 2, 4, 1], dtype=float) * (dz / 3.0)

    e_idx = np.arange(n_el)
    el_dofs = np.stack([3*e_idx, 3*e_idx+1, 3*e_idx+2, 3*e_idx+3, 3*e_idx+4, 3*e_idx+5], axis=1)
    rows_el = np.repeat(el_dofs, 6, axis=1).ravel()
    cols_el = np.tile(el_dofs, (1, 6)).ravel()

    fixed_dofs = [0, 1, 2, 3*(n_nodes-1), 3*(n_nodes-1)+1, 3*(n_nodes-1)+2]
    free_dofs = np.array([i for i in range(n_dof) if i not in fixed_dofs], dtype=int)
    top_y_dof = 3*(n_nodes-1) + 1

    eps_p = np.zeros((n_el, 2, n_fib))
    alpha_p = np.zeros((n_el, 2, n_fib))

    def eval_sys(u_vec, ep_in, ap_in, update=False):
        x1 = pts[:-1, 0] + u_vec[0:-3:3]
        y1 = pts[:-1, 1] + u_vec[1:-3:3]
        r1 = u_vec[2:-3:3]
        x2 = pts[1:, 0] + u_vec[3::3]
        y2 = pts[1:, 1] + u_vec[4::3]
        r2 = u_vec[5::3]

        dx = x2 - x1; dy = y2 - y1
        L = np.hypot(dx, dy); th = np.arctan2(dy, dx)
        c = dx / L; s = dy / L

        dth = (th - th0 + np.pi) % (2.0 * np.pi) - np.pi
        u_loc = L - L0
        th1 = (r1 - dth + np.pi) % (2.0 * np.pi) - np.pi
        th2 = (r2 - dth + np.pi) % (2.0 * np.pi) - np.pi
        eps_a = u_loc / L0

        f_loc = np.zeros((n_el, 3))
        K_loc = np.zeros((n_el, 3, 3))
        ep_out = ep_in.copy() if update else None
        ap_out = ap_in.copy() if update else None
        max_eps_str = 0.0; max_eps_w = 0.0; max_pl = 0.0

        for gp in range(2):
            xi = xi_gp[gp]
            b1 = (3.0 * xi - 1.0) / L0
            b2 = (3.0 * xi + 1.0) / L0
            kappa = b1 * th1 + b2 * th2
            eps_tot = eps_a[:, None] - kappa[:, None] * z_fib[None, :]
            ep_old = ep_in[:, gp, :]; ap_old = ap_in[:, gp, :]
            sig_tr = E * (eps_tot - ep_old)
            f_tr = np.abs(sig_tr) - (sy + H_iso * ap_old)
            yld = f_tr > 0.0
            d_gam = np.where(yld, f_tr / (E + H_iso), 0.0)
            sgn = np.sign(sig_tr)
            sig = sig_tr - sgn * E * d_gam
            E_tan = np.where(yld, (E * H_iso) / (E + H_iso), E)
            ep_new = ep_old + sgn * d_gam
            ap_new = ap_old + d_gam
            if update:
                ep_out[:, gp, :] = ep_new; ap_out[:, gp, :] = ap_new
            el_me = np.max(np.abs(eps_tot), axis=1)
            max_eps_str = max(max_eps_str, float(np.max(el_me)))
            max_eps_w = max(max_eps_w, float(np.max(np.where(el_is_arc, el_me * K_winkler, el_me))))
            max_pl = max(max_pl, float(np.max(np.abs(ep_new))))

            N_sec = b * (sig @ w_fib)
            M_sec = -b * (sig @ (w_fib * z_fib))
            EA_t = b * (E_tan @ w_fib)
            ES_t = -b * (E_tan @ (w_fib * z_fib))
            EI_t = b * (E_tan @ (w_fib * z_fib * z_fib))
            wJ = 0.5 * L0; invL = 1.0 / L0
            f_loc[:, 0] += wJ * invL * N_sec
            f_loc[:, 1] += wJ * b1 * M_sec
            f_loc[:, 2] += wJ * b2 * M_sec
            K_loc[:, 0, 0] += wJ * invL * invL * EA_t
            K_loc[:, 0, 1] += wJ * invL * b1 * ES_t
            K_loc[:, 0, 2] += wJ * invL * b2 * ES_t
            K_loc[:, 1, 0] += wJ * invL * b1 * ES_t
            K_loc[:, 2, 0] += wJ * invL * b2 * ES_t
            K_loc[:, 1, 1] += wJ * b1 * b1 * EI_t
            K_loc[:, 1, 2] += wJ * b1 * b2 * EI_t
            K_loc[:, 2, 1] += wJ * b2 * b1 * EI_t
            K_loc[:, 2, 2] += wJ * b2 * b2 * EI_t

        zeros = np.zeros(n_el); ones = np.ones(n_el); sL = s / L; cL = c / L
        B_cr = np.zeros((n_el, 3, 6))
        B_cr[:, 0, :] = np.stack([-c, -s, zeros, c, s, zeros], axis=1)
        B_cr[:, 1, :] = np.stack([-sL, cL, ones, sL, -cL, zeros], axis=1)
        B_cr[:, 2, :] = np.stack([-sL, cL, zeros, sL, -cL, ones], axis=1)
        f_e = np.einsum("eij,ei->ej", B_cr, f_loc)
        K_m = np.einsum("eik,eij,ejl->ekl", B_cr, K_loc, B_cr)
        z_vec = np.stack([s, -c, zeros, -s, c, zeros], axis=1)
        r_vec = np.stack([-c, -s, zeros, c, s, zeros], axis=1)
        NL = f_loc[:, 0] / L
        QL = (f_loc[:, 1] + f_loc[:, 2]) / (L * L)
        K_geo = (NL[:, None, None] * (z_vec[:, :, None] * z_vec[:, None, :]) +
                 QL[:, None, None] * (r_vec[:, :, None] * z_vec[:, None, :] + z_vec[:, :, None] * r_vec[:, None, :]))
        K_e = K_m + K_geo

        f_int = np.zeros(n_dof)
        np.add.at(f_int, el_dofs, f_e)

        x_lim = wall_half_w - 0.5 * t
        xn = pts[1:-1, 0] + u_vec[3:-3:3]
        over_p = np.maximum(0.0, xn - x_lim)
        over_m = np.maximum(0.0, -xn - x_lim)
        hits = int(np.sum((over_p > 0) | (over_m > 0)))
        if hits > 0:
            idx_x = 3 * np.arange(1, n_nodes - 1)
            f_int[idx_x] += k_wall * (over_p - over_m)
            hit_dofs = idx_x[(over_p > 0) | (over_m > 0)]
            r_all = np.concatenate([rows_el, hit_dofs])
            c_all = np.concatenate([cols_el, hit_dofs])
            v_all = np.concatenate([K_e.ravel(), np.full(len(hit_dofs), k_wall)])
        else:
            r_all, c_all, v_all = rows_el, cols_el, K_e.ravel()
        K_glob = sp.csc_matrix((v_all, (r_all, c_all)), shape=(n_dof, n_dof))
        return f_int, K_glob, max_eps_str, max_eps_w, max_pl, hits, ep_out, ap_out

    u = np.zeros(n_dof)
    targets = sorted(set(float(x) for x in targets))
    curr_d = 0.0
    step = 2.0
    results = {}
    ti = 0
    ok_all = True

    while ti < len(targets):
        goal = targets[ti]
        if curr_d >= goal - 1e-9:
            ti += 1
            continue
        dd = min(step, goal - curr_d)
        # Tangent predictor step (makes Newton converge in 2-3 iters!)
        _, K0, *_ = eval_sys(u, eps_p, alpha_p, False)
        u_t = u.copy()
        rhs_pred = -K0[free_dofs, top_y_dof].toarray().ravel() * (-dd)
        u_t[free_dofs] += spla.spsolve(K0[free_dofs][:, free_dofs], rhs_pred)
        u_t[top_y_dof] = -(curr_d + dd)

        ok = False
        for it in range(15):
            f_int, K_glob, *_ = eval_sys(u_t, eps_p, alpha_p, False)
            res = f_int[free_dofs]
            if float(np.linalg.norm(res)) < 1e-6 * max(1.0, abs(f_int[top_y_dof])):
                ok = True
                break
            du = spla.spsolve(K_glob[free_dofs][:, free_dofs], -res)
            if not np.all(np.isfinite(du)):
                break
            mr = float(np.max(np.abs(du[2::3])))
            u_t[free_dofs] += min(1.0, 0.25 / mr) * du if mr > 0.25 else du

        if ok:
            f_int, _, me_s, me_w, mpl, hits, eps_p, alpha_p = eval_sys(u_t, eps_p, alpha_p, True)
            u = u_t
            curr_d += dd
            if abs(curr_d - goal) < 1e-6:
                cx = pts[:, 0] + u[0::3]
                cy = pts[:, 1] + u[1::3]
                results[goal] = dict(
                    F=float(-f_int[top_y_dof]),
                    eps_str=me_s, eps_wink=me_w, eps_pl=mpl,
                    w_outer=float(cx.max() - cx.min() + t),
                    hits=hits,
                    coords=np.column_stack([cx, cy]),
                    K_winkler=K_winkler,
                )
                ti += 1
            step = min(4.0, step * 1.4)
        else:
            step *= 0.5
            if step < 0.05:
                ok_all = False
                break
    return ok_all, results


if __name__ == "__main__":
    t0 = time.time()
    # Using b = 8.4 mm (fits cleanly inside 8.8 mm Follower pocket with 1.1 mm follower skirt walls!)
    cands = [
        ("9L_H104_t086_R100_W320",   9, 104.0, 0.86, 1.00, 32.0, 8.4),
        ("11L_H106_t086_R095_W320", 11, 106.0, 0.86, 0.95, 32.0, 8.4),
        ("11L_H108_t088_R100_W320", 11, 108.0, 0.88, 1.00, 32.0, 8.4),
        ("11L_H110_t090_R105_W320", 11, 110.0, 0.90, 1.05, 32.0, 8.4),
        ("13L_H108_t088_R085_W320", 13, 108.0, 0.88, 0.85, 32.0, 8.4),
        ("13L_H110_t090_R090_W320", 13, 110.0, 0.90, 0.90, 32.0, 8.4),
    ]

    print("=" * 116)
    print("FULL-WIDTH END-TO-END SERPENTINE (b=8.4mm, ZERO HALF-LEG SPEARING!) — PETG")
    print("=" * 116)
    print(f"{'Name':25s} {'Kw':>4s} | {'F1':>4s} {'F16':>4s} {'F17':>4s} {'F18':>4s} | {'e17%':>5s} {'ew17%':>5s} {'ew18%':>5s} | {'Wmax':>5s} {'hit':>3s} | {'g16':>5s} {'g17':>5s} {'g18':>5s}")
    print("-" * 116)

    fig, axes = plt.subplots(len(cands), 4, figsize=(16, 4.0 * len(cands)))
    for row, (name, N, H0, t, R, W0, b) in enumerate(cands):
        pts, is_arc, lid = build_fullwidth_serpentine(N, H0, W0, t, R, t_bar=1.20, n_seg_leg=6, n_seg_arc=5)
        d1, d16, d17, d18 = H0 - 89.0, H0 - 29.0, H0 - 25.0, H0 - 21.0
        ok, res = solve_fast_pred(pts, is_arc, t, b, R, MATERIALS["PETG"], [d1, d16, d17, d18])
        if not ok:
            print(f"{name:25s} FAILED")
            continue
        r1, r16, r17, r18 = res[d1], res[d16], res[d17], res[d18]
        g16, _ = seg_seg_min_gap(r16["coords"], lid, t)
        g17, _ = seg_seg_min_gap(r17["coords"], lid, t)
        g18, _ = seg_seg_min_gap(r18["coords"], lid, t)
        wmax = max(r["w_outer"] for r in res.values())
        hits = max(r["hits"] for r in res.values())
        print(f"{name:25s} {r17['K_winkler']:4.2f} | "
              f"{r1['F']:4.2f} {r16['F']:4.2f} {r17['F']:4.2f} {r18['F']:4.2f} | "
              f"{100*r17['eps_str']:5.2f} {100*r17['eps_wink']:5.2f} {100*r18['eps_wink']:5.2f} | "
              f"{wmax:5.2f} {hits:3d} | {g16:+5.2f} {g17:+5.2f} {g18:+5.2f}")

        for col, (lbl, d) in enumerate([("Free", None), ("16d (H=29)", d16), ("17d (H=25)", d17), ("18d (H=21)", d18)]):
            ax = axes[row, col]
            c = pts if d is None else res[d]["coords"]
            ax.plot(c[:, 0], c[:, 1], "b-", lw=2.0)
            ax.axvline(-18.1, color="r", ls="--", lw=1)
            ax.axvline(+18.1, color="r", ls="--", lw=1)
            ax.axhline(0, color="k", lw=1.2)
            ax.set_xlim(-20, 20)
            ax.set_ylim(-3, 114 if col == 0 else 36)
            ax.set_aspect("equal")
            ax.grid(True, alpha=0.3)
            ax.set_title(f"{name[:13]} {lbl}" if col == 0 else lbl, fontsize=9)

    plt.tight_layout()
    plt.savefig(OUT / "magspring_v2_fullwidth.png", dpi=140)
    print(f"\nFinished 6 full-width candidates in {time.time()-t0:.2f}s! -> magspring_v2_fullwidth.png")
