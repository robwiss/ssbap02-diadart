"""Elastic-plastic fiber-section corotational beam audit of SSBAP02 springs.
Simulates full load -> unload -> reload cycle to get:
- Peak tensile strain (vs Bambu PC's 3.8% breaking elongation!)
- Shot 1 recoverable elastic energy & launch speed
- Permanent set after shot 1
- Shot 2+ (shakedown) recoverable energy & launch speed
Tests BOTH Opus's designs (PETG60/65/70, PC80/90) AND the original 10-leg spring
in both PETG and PC!
"""
import sys, json, numpy as np, scipy.sparse as sps, scipy.sparse.linalg as spl
sys.path.insert(0, '/tmp/spring')
import fe

summary = json.load(open('/tmp/spring/final/summary.json'))

def make_orig_clamped(ds=0.25):
    """Original 10-leg spring starting at bottom of leg 1 (same topology as Opus's original model)."""
    t = 1.2; nlegs = 10; X0 = 193.941; X1 = 225.741; YB = 197.041; YT = 208.108
    pitch = (X1 - X0 - t) / (nlegs - 1); R = pitch / 2.0
    yb = YB + R + t/2; yt = YT - R - t/2
    xs = [X0 + t/2 + i*pitch for i in range(nlegs)]
    pts = [(xs[0], yb)]; kinds = ['k']
    def add_line(a, b, k):
        L = np.hypot(b[0]-a[0], b[1]-a[1]); m = max(2, int(np.ceil(L/ds)))
        for s in np.linspace(0, 1, m+1)[1:]:
            pts.append((a[0]+(b[0]-a[0])*s, a[1]+(b[1]-a[1])*s)); kinds.append(k)
    def add_arc(c, r, a0, a1, k):
        m = max(6, int(np.ceil(abs(a1-a0)*r/ds)))
        for a in np.linspace(a0, a1, m+1)[1:]:
            pts.append((c[0]+r*np.cos(a), c[1]+r*np.sin(a))); kinds.append(k)
    for i in range(nlegs - 1):
        if i % 2 == 0:
            add_arc((xs[i]+R, yb), R, np.pi, 2*np.pi, 'k')
            if i+1 < nlegs - 1: add_line((xs[i+1], yb), (xs[i+1], yt), 'l')
            else: add_line((xs[i+1], yb), (xs[i+1], 205.824), 'L')
        else:
            add_arc((xs[i]+R, yt), R, np.pi, 0, 'k')
            add_line((xs[i+1], yt), (xs[i+1], yb), 'l')
    X = np.array(pts); tn = np.full(len(X), t); kinds = np.array(kinds)
    return X, tn, kinds, dict(rc=R, pitch=pitch)

def run_ep_cycle(X, tn, kinds, rc, D, E, sig_y, hardening=0.02, steps_load=35, steps_unload=35, walls=False, chamber_gap=0.33):
    """Corotational 2-point Gauss, 21-fiber elastic-plastic beam with curved-beam Winkler kinematics on 'k' elements."""
    nn = len(X); ne = nn - 1
    tel = (tn[1:] + tn[:-1]) / 2.0
    ek = kinds[1:]
    dX = np.diff(X, axis=0); L0 = np.hypot(*dX.T); b0 = np.arctan2(dX[:, 1], dX[:, 0])
    idx = np.stack([3*np.arange(ne)+k for k in range(3)] + [3*np.arange(1, nn)+k for k in range(3)], 1)
    rows = np.repeat(idx, 6, 1).ravel(); cols = np.tile(idx, (1, 6)).ravel()
    E3 = np.zeros((ne, 6)); E3[:, 2] = 1.0; E6 = np.zeros((ne, 6)); E6[:, 5] = 1.0
    oe = lambda a, b: np.einsum('ei,ej->eij', a, b)

    # 2-point Gauss quadrature along element length xi in [0, 1]
    xi_g = np.array([0.5 - 0.5/np.sqrt(3.0), 0.5 + 0.5/np.sqrt(3.0)])
    # Curvature shape functions: for local rotations t1, t2:
    # M(xi) = EI * [ (4 - 6*xi)*t1/L0 + (-2 + 6*xi)*t2/L0 ] (Wait: at xi=0, M=M1=EI*(4t1+2t2)/L0 -> wait sign!)
    # Let's check exact Hermite beam:
    # w(xi) = L*(xi - 2xi^2 + xi^3)*t1 + L*(-xi^2 + xi^3)*t2
    # w''(xi) = [(-4 + 6xi)*t1 + (-2 + 6xi)*t2] / L
    # Virtual work: int_0^L M * delta(w'') dx = M_int_1 * dt1 + M_int_2 * dt2
    # where M_int = -EI*w'' -> M_1 = int (-4+6xi)/L * (-EI*w'') * L dxi = EI/L*(4t1+2t2)!!
    # YES! Let kappa(xi) = -w''(xi) = [(4 - 6*xi)*t1 + (2 - 6*xi)*t2] / L0!
    # Check: at xi=0: (4t1+2t2)/L0; at xi=1: (-2t1-4t2)/L0 -> wait! M2 = EI/L0*(2t1+4t2)!
    # Check integral of kappa(xi) * dkappa/dt1 * L0 dxi:
    # int_0^1 (4-6xi)^2 dxi = [16 - 48/2 + 36/3] = 16 - 24 + 12 = 4. YES!
    # int_0^1 (4-6xi)(2-6xi) dxi = [8 - 36/2 + 36/3] = 8 - 18 + 12 = 2. YES!
    # int_0^1 (2-6xi)^2 dxi = [4 - 24/2 + 36/3] = 4 - 12 + 12 = 4. YES!
    # Wait: d(kappa)/dt1 = (4 - 6*xi)/L0, d(kappa)/dt2 = (2 - 6*xi)/L0!
    # Check: if t1=0, t2=1: kappa(0)=2/L0, kappa(1)=-4/L0 -> M(1) = -M2, virtual work = int M(xi)*(2-6xi) dxi = EI/L0*(2t1+4t2) = M2!
    # Let's verify in elastic limit: sum_g 0.5 * L0 * EI * [(4-6xi)t1/L0 + (2-6xi)t2/L0] * (4-6xi)/L0 = EI/L0*(4t1+2t2)! EXACT!
    c1_g = (4.0 - 6.0 * xi_g) / L0[:, None]   # (ne, 2)
    c2_g = (2.0 - 6.0 * xi_g) / L0[:, None]   # (ne, 2)

    # 21 fibers across thickness (Simpson / midpoint rule)
    nf = 25
    sf = np.linspace(-0.5 + 0.5/nf, 0.5 - 0.5/nf, nf)  # [-0.5, 0.5]
    # fiber coordinate z (ne, nf) and fiber area dA (ne, nf)
    z = tel[:, None] * sf[None, :]                     # (ne, nf)
    dA = (fe.H * tel / nf)[:, None]                    # (ne, 1)

    # Curved-beam factor on fiber strain:
    # For straight element: strain_bend = kappa * z
    # For curved element of centerline radius rc:
    # Exact Winkler kinematics: eps(z) = eps0 + kappa * (z * rc / (rc + z)) ?
    # Wait: check! In Winkler, neutral axis is at e = rc - rn, and eps(z) = dphi * (z + e) / (rc + z)
    # where purely zero axial force requires int eps(z) dA = 0 => int (z + e)/(rc + z) dz = 0 =>
    # int (1 - (rc - e)/(rc + z)) dz = t - (rc - e)*ln(ro/ri) = 0 => rc - e = t/ln(ro/ri) = rn!
    # And M = int E*eps(z)*z dA = E*dphi * A*e, so dphi = M/(E*A*e).
    # For an element of arc length L0 = rc*phi0, effective bending stiffness is (EAe*rc), vs straight EI:
    # Let's compute exact fiber lever arm factor g_curv(z) = (z + e) / (rc + z) * (I / (A * e)) * (1 / z) ??
    # Wait: simpler! Using exact Winkler strain-displacement:
    # eps(z) = eps_c + kappa_c * y_eff(z), where for curved beam:
    # Let's verify elastic stiffness & inner-fiber stress!
    # In curved beam: eps(z) = (eps0 * rc + kappa * rc * z) / (rc + z) -> wait: if eps0=0, int (rc*z/(rc+z)) dz != 0,
    # so neutral axis shifts automatically when axial equilibrium N=0 is enforced!
    # Let's check what inner-fiber stress (eps0*rc + kappa*rc*z)/(rc+z) gives when N=0!
    # N = E*H*int_{-t/2}^{t/2} (eps0*rc + kappa*rc*z)/(rc+z) dz = 0
    # => eps0*rc*ln(ro/ri) + kappa*rc*(t - rc*ln(ro/ri)) = 0
    # => eps0 = kappa * (rc - t/ln(ro/ri)) = kappa * (rc - rn) = kappa * e_!
    # Then eps(z) = kappa * rc * (z + e_) / (rc + z)!!
    # Then M = E*H*int eps(z)*z dz = E*kappa*rc*A*e_!
    # Then sigma(z=-t/2) = E*kappa*rc*(-t/2 + e_)/(rc - t/2) = -M * (rn - ri) / (A * e_ * ri)!!
    # EXACT WINKLER FORMULA AUTOMATICALLY!!
    # Wait: only catch is the sign of curvature (which side is inside of the bend: +z or -z!).
    # Wait: in our meander, bends alternate top (concave down) and bottom (concave up), AND the local element frame
    # rotates around each bend in a consistent direction! Actually, since bending moment always closes or opens the bend,
    # inner fiber is ALWAYS on the side where |z| = t/2 gives the smaller radius rc - t/2!
    # Specifically, for arc angles in fe.py:
    # Let's check sign of curvature of the initial polyline at each 'k' element!
    # Initial turning angle from element e-1 to e+1 gives signed curvature!
    is_k = (ek == 'k')
    # Determine which side (+z or -z) is the inside of the bend for each element:
    # In local frame: +x_loc = (c0, s0), +y_loc = (-s0, c0). Center of curvature is on +y_loc if bend turns CCW (db > 0), -y_loc if CW (db < 0).
    # Wait: in our beam, z > 0 corresponds to fiber on -y_loc or +y_loc?
    # Check: w(xi) is displacement in +y_loc. w'' > 0 means beam curves toward +y_loc (top fibers in compression: eps = -y_loc * w'').
    # Earlier we defined kappa = -w'', so eps = +y_loc * kappa! Thus z = y_loc!
    # Check turning direction of initial polyline:
    db_init = np.zeros(ne)
    if ne > 2:
        d1 = (b0[1:] - b0[:-1] + np.pi) % (2*np.pi) - np.pi
        db_init[:-1] += 0.5 * d1; db_init[1:] += 0.5 * d1
        db_init[0] = d1[0]; db_init[-1] = d1[-1]
    curv_sign = np.where(db_init >= 0, 1.0, -1.0)  # +1 means center of curvature is at z = +rc, so r(z) = rc - z*curv_sign!
    # Wait: check! If center is at +rc, fiber at z = +t/2 is INNER fiber with radius rc - t/2!
    # So r(z) = rc - curv_sign * z.
    # For straight elements (not is_k): r_ratio = 1.0!
    r_ratio = np.where(is_k[:, None], rc / np.maximum(rc - curv_sign[:, None] * z, 0.05), 1.0)
    # Wait: in curved beam, cross-section area element is dA (thickness dz), and arc length is ds(z) = L0 * (r(z)/rc) = L0 / r_ratio!
    # Wait: exact energy integral is int (1/2) E eps(z)^2 (r(z)/rc) dA dx!
    # Because eps(z) = (eps0 + kappa*z) * (rc/r(z)), the Jacobian (r(z)/rc) cancels ONE factor of (rc/r(z)):
    # dU/deps0 = int sigma(z) * (rc/r(z)) * (r(z)/rc) dA = int sigma(z) dA  (N!)
    # dU/dkappa = int sigma(z) * z * (rc/r(z)) * (r(z)/rc) dA = int sigma(z) * z dA  (M!)
    # THAT IS BEAUTIFUL! Exact variational consistency:
    # Strain: eps(z) = (eps0 + kappa*z) * r_ratio
    # Stress resultants: N = sum sigma(z) * dA, M = sum sigma(z) * z * dA!
    # Tangents: dN/deps0 = sum E_t * r_ratio * dA, dN/dk = sum E_t * z * r_ratio * dA, dM/dk = sum E_t * z^2 * r_ratio * dA!
    # Let's double check elastic M when N=0:
    # N = E*sum (eps0 + k*z)*r_ratio dA = 0 => eps0 = -k * (sum z*r_ratio dA)/(sum r_ratio dA)
    # M = E*sum (eps0 + k*z)*z*r_ratio dA -> matches exact Winkler!

    # Plastic strain state: (ne, 2, nf)
    eps_p = np.zeros((ne, 2, nf))
    H_p = hardening * E
    # Kinematical/isotropic? Use simple linear kinematic hardening (or elastic-perfectly-plastic with tiny 1% hardening)
    # Backstress alpha = H_p * eps_p
    alpha = np.zeros((ne, 2, nf))

    YT_wall = fe.YT + chamber_gap/2.0
    YB_wall = fe.YB - chamber_gap/2.0
    KW = 2e4

    def eval_internal(u, eps_p_old, alpha_old, update=False):
        U = u.reshape(-1, 3)
        dx = dX + U[1:, :2] - U[:-1, :2]
        L = np.hypot(*dx.T); c, s = dx.T / L
        db = (np.arctan2(dx[:, 1], dx[:, 0]) - b0 + np.pi) % (2*np.pi) - np.pi
        t1 = U[:-1, 2] - db; t2 = U[1:, 2] - db
        eps0 = (L - L0) / L0                                     # (ne,)
        kap = c1_g * t1[:, None] + c2_g * t2[:, None]            # (ne, 2)
        # Strain at each (e, g, f):
        eps = (eps0[:, None, None] + kap[:, :, None] * z[:, None, :]) * r_ratio[:, None, :]
        # Return mapping (1D kinematic hardening)
        sig_tr = E * (eps - eps_p_old)
        xi_tr = sig_tr - alpha_old
        f_y = np.abs(xi_tr) - sig_y
        plas = f_y > 0.0
        dgam = np.where(plas, f_y / (E + H_p), 0.0)
        sgn = np.sign(xi_tr)
        deps_p = dgam * sgn
        sig = sig_tr - E * deps_p
        Et = np.where(plas, E * H_p / (E + H_p), E)

        # Integrate over fibers -> (ne, 2)
        Ng = np.sum(sig * dA[:, None, :], axis=2)                # (ne, 2)
        Mg = np.sum(sig * z[:, None, :] * dA[:, None, :], axis=2)# (ne, 2)
        # Consistent section tangent (ne, 2)
        EA_g = np.sum(Et * r_ratio[:, None, :] * dA[:, None, :], axis=2)
        ES_g = np.sum(Et * z[:, None, :] * r_ratio[:, None, :] * dA[:, None, :], axis=2)
        EI_g = np.sum(Et * (z[:, None, :]**2) * r_ratio[:, None, :] * dA[:, None, :], axis=2)

        # Integrate over 2 Gauss points (weights 0.5, 0.5)
        # Virtual work: int_0^L0 [N*deps0 + M*dkap] dx
        # deps0 = (1/L0)*dL, dkap = c1_g*dt1 + c2_g*dt2
        # So generalized forces conjugate to (u_L, t1, t2) are:
        Nf = 0.5 * (Ng[:, 0] + Ng[:, 1])
        M1 = 0.5 * L0 * (Mg[:, 0] * c1_g[:, 0] + Mg[:, 1] * c1_g[:, 1])
        M2 = 0.5 * L0 * (Mg[:, 0] * c2_g[:, 0] + Mg[:, 1] * c2_g[:, 1])

        # Local 3x3 tangent D_loc for (u_L, t1, t2):
        # dNf/du_L = 0.5/L0 * sum EA_g
        D00 = 0.5 * (EA_g[:, 0] + EA_g[:, 1]) / L0
        D01 = 0.5 * (ES_g[:, 0]*c1_g[:, 0] + ES_g[:, 1]*c1_g[:, 1])
        D02 = 0.5 * (ES_g[:, 0]*c2_g[:, 0] + ES_g[:, 1]*c2_g[:, 1])
        D11 = 0.5 * L0 * (EI_g[:, 0]*c1_g[:, 0]**2 + EI_g[:, 1]*c1_g[:, 1]**2)
        D12 = 0.5 * L0 * (EI_g[:, 0]*c1_g[:, 0]*c2_g[:, 0] + EI_g[:, 1]*c1_g[:, 1]*c2_g[:, 1])
        D22 = 0.5 * L0 * (EI_g[:, 0]*c2_g[:, 0]**2 + EI_g[:, 1]*c2_g[:, 1]**2)

        z0 = np.zeros(ne)
        Bv = np.stack([-c, -s, z0, c, s, z0], 1)
        zv = np.stack([s, -c, z0, -s, c, z0], 1)
        B1 = E3 - zv / L[:, None]
        B2 = E6 - zv / L[:, None]
        fe_vec = Bv * Nf[:, None] + B1 * M1[:, None] + B2 * M2[:, None]
        f = np.bincount(idx.ravel(), fe_vec.ravel(), 3*nn)

        Ke = (D00[:, None, None]*oe(Bv, Bv)
              + D01[:, None, None]*(oe(Bv, B1) + oe(B1, Bv))
              + D02[:, None, None]*(oe(Bv, B2) + oe(B2, Bv))
              + D11[:, None, None]*oe(B1, B1)
              + D12[:, None, None]*(oe(B1, B2) + oe(B2, B1))
              + D22[:, None, None]*oe(B2, B2)
              + (Nf/L)[:, None, None]*oe(zv, zv)
              + ((M1+M2)/L**2)[:, None, None]*(oe(Bv, zv) + oe(zv, Bv)))
        K = sps.csr_matrix((Ke.ravel(), (rows, cols)), shape=(3*nn, 3*nn))
        if walls:
            y = X[:, 1] + u[1::3]
            over = np.maximum(y + tn/2 - YT_wall, 0.0) - np.maximum(YB_wall - (y - tn/2), 0.0)
            f[1::3] += KW * over
            K = K + sps.csr_matrix((KW * (over != 0), (np.arange(nn)*3+1, np.arange(nn)*3+1)), shape=K.shape)

        if update:
            return f, K, eps_p_old + deps_p, alpha_old + H_p * deps_p, eps, sig
        return f, K

    last = 3*(nn-1)
    fixed = np.array([0, 1, 2, last, last+1, last+2])
    free = np.setdiff1d(np.arange(3*nn), fixed)
    u = np.zeros(3*nn)

    def march(target_d, nsteps, stop_at_zero_F=False):
        nonlocal u, eps_p, alpha
        d0 = -u[last]
        hist = [(d0, None)]
        max_eps = 0.0
        max_eps_p = 0.0
        for st in range(nsteps):
            dup = -(target_d - d0) / nsteps
            f, K = eval_internal(u, eps_p, alpha, False)
            Kc = K.tocsc()
            du_p = spl.spsolve(Kc[free][:, free], -(f[free] + Kc[free][:, [last]].toarray().ravel()*dup))
            u[free] += du_p; u[last] += dup
            for it in range(35):
                f, K = eval_internal(u, eps_p, alpha, False)
                res = np.abs(f[free]).max()
                if res < 1e-6: break
                du = spl.spsolve(K.tocsc()[free][:, free], -f[free])
                u[free] += du
            if res > 1e-2 or not np.isfinite(res):
                return None, 0.0, 0.0
            f, K, eps_p, alpha, eps_now, sig_now = eval_internal(u, eps_p, alpha, True)
            max_eps = max(max_eps, float(np.abs(eps_now).max()))
            max_eps_p = max(max_eps_p, float(np.abs(eps_p).max()))
            d_now = float(-u[last]); F_now = float(-f[last])
            hist.append((d_now, F_now))
            if stop_at_zero_F and F_now <= 0.0:
                break
        hist[0] = (hist[0][0], 0.0 if len(hist) < 2 else hist[0][1])
        return hist, max_eps, max_eps_p

    # Load 1: 0 -> D
    h_load1, eps_max1, eps_p1 = march(D, steps_load)
    if h_load1 is None: return None
    h_load1[0] = (0.0, 0.0)
    F_peak1 = h_load1[-1][1]
    U_in1 = np.trapezoid([c[1] for c in h_load1], [c[0] for c in h_load1])

    # Unload 1: D -> 0 (stopping when F crosses 0)
    h_un1, _, _ = march(0.0, steps_unload, stop_at_zero_F=True)
    if h_un1 is None: return None
    h_un1[0] = (h_load1[-1][0], F_peak1)
    # Interpolate exact zero crossing of F for permanent set and recoverable energy
    ds_u = np.array([c[0] for c in h_un1]); Fs_u = np.array([c[1] for c in h_un1])
    if Fs_u[-1] <= 0.0 and len(Fs_u) >= 2 and Fs_u[-2] > 0.0:
        frac = Fs_u[-2] / (Fs_u[-2] - Fs_u[-1])
        d_set = ds_u[-2] + frac * (ds_u[-1] - ds_u[-2])
        ds_u[-1] = d_set; Fs_u[-1] = 0.0
    else:
        d_set = ds_u[-1]
    # Note ds_u decreases from D to d_set
    U_rec1 = float(-np.trapezoid(Fs_u, ds_u))

    # Reload 2: from current state back to D, then unload 2!
    # First bring back to d_set cleanly? Wait: u is just below d_set; march to D!
    h_load2, _, _ = march(D, steps_load)
    if h_load2 is None: return None
    F_peak2 = h_load2[-1][1]
    h_un2, _, _ = march(0.0, steps_unload, stop_at_zero_F=True)
    if h_un2 is None: return None
    h_un2[0] = (D, F_peak2)
    ds_u2 = np.array([c[0] for c in h_un2]); Fs_u2 = np.array([c[1] for c in h_un2])
    if Fs_u2[-1] <= 0.0 and len(Fs_u2) >= 2 and Fs_u2[-2] > 0.0:
        frac = Fs_u2[-2] / (Fs_u2[-2] - Fs_u2[-1])
        d_set2 = ds_u2[-2] + frac * (ds_u2[-1] - ds_u2[-2])
        ds_u2[-1] = d_set2; Fs_u2[-1] = 0.0
    else:
        d_set2 = ds_u2[-1]
    U_rec2 = float(-np.trapezoid(Fs_u2, ds_u2))

    return dict(
        F1=round(F_peak1, 2), U_in1=round(U_in1, 2), U_rec1=round(U_rec1, 2),
        d_set1=round(float(d_set), 2), F2=round(F_peak2, 2), U_rec2=round(U_rec2, 2),
        d_set2=round(float(d_set2), 2), eps_max_pct=round(100*eps_max1, 2),
        eps_p_pct=round(100*eps_p1, 2)
    )

# First sanity check: elastic limit (sig_y = 1e6) must match fe.py!
print("="*105)
print("SANITY CHECK: ELASTIC LIMIT (sig_y = 1e6 MPa) VS OPUS fe.py")
print("="*105)
Xo, tno, ko, infoo = make_orig_clamped()
r_chk = run_ep_cycle(Xo, tno, ko, infoo['rc'], 10.883, 1950.0, sig_y=1e6, steps_load=25, steps_unload=10)
print("Orig PETG (elastic): ", r_chk, "  [Opus: F=10.82, U=59.1]")

for name in ('PETG70', 'PC90'):
    p = dict(summary[name]['params']); p['nlegs'] = int(p['nlegs']); p['ds'] = 0.25
    X, tn, k, info = fe.rect_meander(**p)
    E = 1950.0 if name.startswith('PETG') else 2310.0
    r_c = run_ep_cycle(X, tn, k, info['rc'], 7.2, E, sig_y=1e6, steps_load=25, steps_unload=10)
    print(f"{name:8s} (elastic): ", r_c, f"  [Opus: F={summary[name]['checks']['7.2']['F']}, U={summary[name]['U']:.2f}]")

print("\n" + "="*105)
print("ELASTIC-PLASTIC REALITY CHECK: SHOT 1 & SHOT 2+ RECOVERABLE ENERGY, SET, PEAK STRAIN & LAUNCH SPEED")
print("="*105)
# Launch efficiency eta from Opus's LaunchEfficiency:
# orig: m = 0.7985 g, eta = 0.82 (2D FE was 0.832, 1D 0.874 -> let's use 0.82 for orig, and Opus's exact eta for new!)
def v_launch(U, m, eta): return np.sqrt(2.0 * eta * max(U, 0.0) / m)

cases = [
    # (label, geom, D, E, sig_y, m_g, eta)
    ("ORIG PETG (Bambu tens sy=51)",  "orig",   10.883, 1950.0, 51.0, 0.7985, 0.82),
    ("ORIG PETG (optimistic sy=60)",  "orig",   10.883, 1950.0, 60.0, 0.7985, 0.82),
    ("ORIG PETG (linear elastic)",    "orig",   10.883, 1950.0, 1e6,  0.7985, 0.82),
    ("ORIG in PC (Bambu tens sy=55)", "orig",   10.883, 2310.0, 55.0, 0.7665, 0.82),
    ("ORIG in PC (bulk yield sy=65)", "orig",   10.883, 2310.0, 65.0, 0.7665, 0.82),

    ("PETG60 @7.2 (sy=51)",           "PETG60",  7.2,   1950.0, 51.0, 0.781,  0.84),
    ("PETG65 @7.2 (sy=51)",           "PETG65",  7.2,   1950.0, 51.0, 0.792,  0.82),
    ("PETG70 @7.2 (sy=51)",           "PETG70",  7.2,   1950.0, 51.0, 0.805,  0.84),
    ("PETG70 @6.85 real (sy=51)",     "PETG70",  6.85,  1950.0, 51.0, 0.805,  0.84),
    ("PETG70 @7.2 (optimistic sy=60)","PETG70",  7.2,   1950.0, 60.0, 0.805,  0.84),

    ("PC80 @7.2 (Bambu tens sy=55)",  "PC80",    7.2,   2310.0, 55.0, 0.785,  0.84),
    ("PC80 @7.2 (bulk yield sy=65)",  "PC80",    7.2,   2310.0, 65.0, 0.785,  0.84),
    ("PC90 @7.2 (Bambu tens sy=55)",  "PC90",    7.2,   2310.0, 55.0, 0.760,  0.83),
    ("PC90 @7.2 (bulk yield sy=65)",  "PC90",    7.2,   2310.0, 65.0, 0.760,  0.83),
    ("PC90 @6.85 real (sy=65)",       "PC90",    6.85,  2310.0, 65.0, 0.760,  0.83),
    ("PC90 @7.2 (linear elastic)",    "PC90",    7.2,   2310.0, 1e6,  0.760,  0.83),
]

print(f"{'Case':34s} | {'F1':>5s} | {'U_in':>5s} | {'U_r1':>5s} | {'set1':>4s} | {'U_r2':>5s} | {'eps%':>5s} | {'v1':>5s} | {'v2':>5s}")
print("-"*105)
for label, geom, D, E, sy, m, eta in cases:
    if geom == "orig":
        X, tn, k, info = make_orig_clamped()
    else:
        p = dict(summary[geom]['params']); p['nlegs'] = int(p['nlegs']); p['ds'] = 0.25
        X, tn, k, info = fe.rect_meander(**p)
    r = run_ep_cycle(X, tn, k, info['rc'], D, E, sig_y=sy, steps_load=35, steps_unload=35)
    if r is None:
        print(f"{label:34s} | FAILED TO CONVERGE")
        continue
    v1 = v_launch(r['U_rec1'], m, eta)
    v2 = v_launch(r['U_rec2'], m, eta)
    print(f"{label:34s} | {r['F1']:5.2f} | {r['U_in1']:5.1f} | {r['U_rec1']:5.1f} | {r['d_set1']:4.2f} | {r['U_rec2']:5.1f} | {r['eps_max_pct']:5.2f} | {v1:5.2f} | {v2:5.2f}")
