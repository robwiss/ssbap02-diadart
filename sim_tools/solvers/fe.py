"""Corotational 2D beam FE for the flat meander spring (SSBAP02), plus geometry builder."""
import numpy as np, scipy.sparse as sps, scipy.sparse.linalg as spl
from scipy.spatial import cKDTree
from shapely.geometry import Polygon, box, Point, LineString
from shapely.ops import unary_union

X0, YB, YT = 193.941, 197.041, 208.108      # original spring frame (plate 3 copy, object 21)
HEAD_LEG_X, HEAD_TOP_Y = 225.741, 205.824    # last leg right edge (slit side), head-arc join height
H = 4.0                                      # depth (z)
KPEN = 2e4

def rect_meander(nlegs, t_root, t_mid, t_c, rc=0.8, wb=1.6, q=0.5, ds=0.15):
    ytc = YT - t_c/2; ybc = YB + t_c/2
    xl_last = HEAD_LEG_X - t_root/2; x_start = X0 + wb
    xs = np.linspace(x_start + (xl_last - x_start)/nlegs, xl_last, nlegs); pitch = xs[1] - xs[0]
    level = 'top' if nlegs % 2 == 0 else 'bot'    # last leg must run upward into the head
    pts = [(x_start, ytc if level == 'top' else ybc)]; kinds = ['c']; wc = [1.0]
    def add_line(a, b, kind):
        L = np.hypot(b[0]-a[0], b[1]-a[1]); m = max(2, int(np.ceil(L/ds)))
        for s in np.linspace(0, 1, m+1)[1:]:
            pts.append((a[0]+(b[0]-a[0])*s, a[1]+(b[1]-a[1])*s)); kinds.append(kind); wc.append(1.0 if kind == 'c' else 0.0)
    def add_arc(c, r, a0, a1, from_conn):
        m = max(4, int(np.ceil(abs(a1-a0)*r/ds)))
        for f in np.linspace(0, 1, m+1)[1:]:
            a = a0 + (a1-a0)*f
            pts.append((c[0]+r*np.cos(a), c[1]+r*np.sin(a))); kinds.append('k')
            w = (1-f) if from_conn else f; wc.append(w*w*(3-2*w))
    cur = pts[0]
    for i, x in enumerate(xs):
        last = i == len(xs)-1
        if level == 'top':
            assert not last, 'last leg would run downward'
            add_line(cur, (x-rc, ytc), 'c'); add_arc((x-rc, ytc-rc), rc, np.pi/2, 0, True)
            add_line((x, ytc-rc), (x, ybc+rc), 'l'); add_arc((x+rc, ybc+rc), rc, np.pi, 1.5*np.pi, False)
            cur = (x+rc, ybc); level = 'bot'
        else:
            add_line(cur, (x-rc, ybc), 'c'); add_arc((x-rc, ybc+rc), rc, -np.pi/2, 0, True)
            if last: add_line((x, ybc+rc), (x, HEAD_TOP_Y), 'L')
            else:
                add_line((x, ybc+rc), (x, ytc-rc), 'l'); add_arc((x+rc, ytc-rc), rc, np.pi, 0.5*np.pi, False)
                cur = (x+rc, ytc); level = 'top'
    P = np.array(pts); kinds = np.array(kinds); wc = np.array(wc)
    ym = (YT+YB)/2; hl = (ytc-rc) - ym
    arm = np.clip(np.abs(P[:, 1]-ym)/hl, 0, 1)
    tl = t_mid + (t_root-t_mid)*arm**q
    t = np.select([kinds == 'l', kinds == 'L', kinds == 'c'], [tl, t_root, t_c], t_root+(t_c-t_root)*wc)
    return P, t, kinds, dict(pitch=pitch, xs=xs, ytc=ytc, ybc=ybc, rc=rc, wb=wb)

def make_internal(X, tel, tn, E, walls):
    nn = len(X); ne = nn-1; A = H*tel; I = H*tel**3/12
    dX = np.diff(X, axis=0); L0 = np.hypot(*dX.T); b0 = np.arctan2(dX[:, 1], dX[:, 0])
    idx = np.stack([3*np.arange(ne)+k for k in range(3)]+[3*np.arange(1, nn)+k for k in range(3)], 1)
    rows = np.repeat(idx, 6, 1).ravel(); cols = np.tile(idx, (1, 6)).ravel()
    k_ = E*I/L0; ka = E*A/L0
    E3 = np.zeros((ne, 6)); E3[:, 2] = 1; E6 = np.zeros((ne, 6)); E6[:, 5] = 1
    oe = lambda a, b: np.einsum('ei,ej->eij', a, b)
    def internal(u, forces=False):
        U = u.reshape(-1, 3); dx = dX+U[1:, :2]-U[:-1, :2]; L = np.hypot(*dx.T); c, s = dx.T/L
        db = (np.arctan2(dx[:, 1], dx[:, 0])-b0+np.pi) % (2*np.pi)-np.pi
        t1 = U[:-1, 2]-db; t2 = U[1:, 2]-db
        Nf = ka*(L-L0); M1 = k_*(4*t1+2*t2); M2 = k_*(2*t1+4*t2)
        if forces: return Nf, M1, M2
        z0 = np.zeros(ne)
        Bv = np.stack([-c, -s, z0, c, s, z0], 1); z = np.stack([s, -c, z0, -s, c, z0], 1)
        B1 = E3-z/L[:, None]; B2 = E6-z/L[:, None]
        fe = Bv*Nf[:, None]+B1*M1[:, None]+B2*M2[:, None]
        f = np.bincount(idx.ravel(), fe.ravel(), 3*nn)
        Ke = (ka[:, None, None]*oe(Bv, Bv)+k_[:, None, None]*(4*oe(B1, B1)+2*oe(B1, B2)+2*oe(B2, B1)+4*oe(B2, B2))
              +(Nf/L)[:, None, None]*oe(z, z)+((M1+M2)/L**2)[:, None, None]*(oe(Bv, z)+oe(z, Bv)))
        K = sps.csr_matrix((Ke.ravel(), (rows, cols)), shape=(3*nn, 3*nn))
        if walls:
            y = X[:, 1]+u[1::3]
            over = np.maximum(y+tn/2-YT, 0)-np.maximum(YB-(y-tn/2), 0)
            f[1::3] += KPEN*over
            K = K+sps.csr_matrix((KPEN*(over != 0), (np.arange(nn)*3+1, np.arange(nn)*3+1)), shape=K.shape)
        return f, K
    return internal

def run(params, D, E, steps=30, walls=True, ret=False):
    X, tn, kinds, info = rect_meander(**params)
    tel = (tn[1:]+tn[:-1])/2
    fi = make_internal(X, tel, tn, E, walls); nn = len(X); last = 3*(nn-1)
    fixed = np.array([0, 1, 2, last, last+1, last+2]); free = np.setdiff1d(np.arange(3*nn), fixed)
    u = np.zeros(3*nn); hist = []
    for st in range(steps):
        f, K = fi(u); K = K.tocsc(); dup = -D/steps
        u[free] += spl.spsolve(K[free][:, free], -(f[free]+K[free][:, [last]].toarray().ravel()*dup)); u[last] += dup
        for it in range(40):
            f, K = fi(u); res = np.abs(f[free]).max()
            if res < 1e-6: break
            u[free] += spl.spsolve(K.tocsc()[free][:, free], -f[free])
        if res > 1e-3 or not np.isfinite(res): return None
        hist.append((-u[last], -f[last]))
    Nf, M1, M2 = fi(u, forces=True); A = H*tel; I = H*tel**3/12
    ek = kinds[1:]; rc = info['rc']
    ri = np.maximum(rc-tel/2, 1e-3); ro = rc+tel/2; rn = tel/np.log(ro/ri); e_ = rc-rn
    Ki = np.where(ek == 'k', (rn-ri)/(A*e_*ri)/(tel/2/I), 1.0)
    sig = abs(Nf)/A+np.maximum(abs(M1), abs(M2))*(tel/2)/I*Ki
    P = X+u.reshape(-1, 3)[:, :2]; s = np.r_[0, np.cumsum(np.hypot(*np.diff(X, axis=0).T))]
    tmax = tn.max()
    pr = cKDTree(P).query_pairs(tmax+1.0, output_type='ndarray'); pr = pr[np.abs(s[pr[:, 0]]-s[pr[:, 1]]) > 2*info['pitch']+2]
    mg = (np.hypot(*(P[pr[:, 0]]-P[pr[:, 1]]).T)-(tn[pr[:, 0]]+tn[pr[:, 1]])/2).min() if len(pr) else 1.0
    pen = max((P[:, 1]+tn/2).max()-YT, YB-(P[:, 1]-tn/2).min())
    out = dict(F=round(hist[-1][1], 2), sigma=round(sig.max(), 1), sig_leg=round(sig[ek == 'l'].max(), 1),
               sig_corner=round(sig[ek == 'k'].max(), 1), min_gap=round(mg, 2), wall_pen=round(pen, 3),
               curve=[(round(d, 3), round(F, 2)) for d, F in hist])
    return (out, (X, P, u, sig, tn, kinds, info)) if ret else out

def outline(params, head_poly):
    """2D polygon: back plate + variable-width strand + original head (x >= HEAD_LEG_X) unchanged."""
    X, tn, kinds, info = rect_meander(**params)
    parts = [box(X0, YB, X0+info['wb'], YT)]
    for i in range(len(X)-1):
        parts.append(unary_union([Point(X[i]).buffer(tn[i]/2, 32), Point(X[i+1]).buffer(tn[i+1]/2, 32)]).convex_hull)
    strand = unary_union(parts)
    R = box(HEAD_LEG_X, 190, 240, 215)
    t_last = params['t_root']
    arc = head_poly.intersection(box(HEAD_LEG_X-max(t_last, 1.2), HEAD_TOP_Y, HEAD_LEG_X, 215))
    bridge = unary_union([arc, box(HEAD_LEG_X-t_last, HEAD_TOP_Y-1.0, HEAD_LEG_X, HEAD_TOP_Y)]).convex_hull
    body = unary_union([strand, bridge, head_poly.intersection(R)])
    body = body.buffer(0.3, quad_segs=16).buffer(-0.3, quad_segs=16)      # fillet concave junctions
    body = unary_union([body.difference(R), head_poly.intersection(R)])   # head region exactly original
    return body.buffer(0)
