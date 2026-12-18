import os, numpy as np, scipy.sparse as sps, scipy.sparse.linalg as spl
import trimesh, manifold3d, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union

OUT = "/home/rob/.gemini/antigravity-cli/brain/16cb4462-544b-4896-b7f7-443113d0f586/scratch/mag_catch_fix"
os.makedirs(OUT, exist_ok=True)

H = 4.0
X0, YB0, YT0, X_TIP = 193.941, 197.041, 208.108, 229.824
YM = 0.5 * (YB0 + YT0)  # 202.5745

# =============================================================================
# 1. DiaDart_PETG_10c & DiaDart_PC_11c with 9.90 mm (y = +/-4.95 mm) rail-glider rear tail
#    - Mag catch hole is 8.40 mm wide (+/-4.20 mm) -> +0.75 mm solid rail overlap per side!
#    - Narrower than 10.10/10.30 mm diamond body and 11.15 mm Object_17 chamber -> zero drag!
# =============================================================================

def solve_ep(nodes, elems, t_el, ib, ifr, D, E, syt, syc, steps=45):
    N = len(nodes); M = len(elems)
    dx0 = nodes[elems[:,1],0]-nodes[elems[:,0],0]; dy0 = nodes[elems[:,1],1]-nodes[elems[:,0],1]
    L0 = np.hypot(dx0, dy0); th0 = np.arctan2(dy0, dx0)
    n_fib = 9; s_fib = np.linspace(-0.5,0.5,n_fib)
    w_fib = np.ones(n_fib); w_fib[0]=0.5; w_fib[-1]=0.5; w_fib /= w_fib.sum()
    xi_gp = np.array([0.5-0.5/np.sqrt(3), 0.5+0.5/np.sqrt(3)]); w_gp = np.array([0.5,0.5])
    ep_p = np.zeros((M,2,n_fib)); e_max_t=0.0
    fixed = np.array([3*ib,3*ib+1,3*ib+2, 3*ifr,3*ifr+1,3*ifr+2], dtype=int)
    free = np.setdiff1d(np.arange(3*N), fixed)
    t_node = np.zeros(N)
    for k,(i,j) in enumerate(elems): t_node[i]=max(t_node[i],t_el[k]); t_node[j]=max(t_node[j],t_el[k])
    def ev(u, commit=False):
        nonlocal e_max_t
        i=elems[:,0]; j=elems[:,1]
        xi=nodes[i,0]+u[3*i]; yi=nodes[i,1]+u[3*i+1]; ti=u[3*i+2]
        xj=nodes[j,0]+u[3*j]; yj=nodes[j,1]+u[3*j+1]; tj=u[3*j+2]
        dx=xj-xi; dy=yj-yi; L=np.hypot(dx,dy); c=dx/L; s=dy/L
        dth=(np.arctan2(dy,dx)-th0+np.pi)%(2*np.pi)-np.pi
        tl1=(ti-dth+np.pi)%(2*np.pi)-np.pi; tl2=(tj-dth+np.pi)%(2*np.pi)-np.pi
        ul=L-L0; N_ax=np.zeros(M); M1=np.zeros(M); M2=np.zeros(M); Kl=np.zeros((M,3,3))
        for gi,(xig,wg) in enumerate(zip(xi_gp,w_gp)):
            b1=(6*xig-4)/L0; b2=(6*xig-2)/L0; eps0=ul/L0; kap=b1*tl1+b2*tl2
            yf=t_el[:,None]*s_fib[None,:]; eps=eps0[:,None]-yf*kap[:,None]
            epo=ep_p[:,gi,:]; str_=E*(eps-epo); Et=E*0.02
            syp=syt+Et*np.maximum(0.0,epo); syn=-syc+Et*np.minimum(0.0,epo)
            dep=np.zeros_like(eps); Etan=np.full_like(eps,E)
            mp=str_>syp; mn=str_<syn
            if np.any(mp): dep[mp]=(str_[mp]-syp[mp])/(E+Et); Etan[mp]=E*Et/(E+Et)
            if np.any(mn): dep[mn]=(str_[mn]-syn[mn])/(E+Et); Etan[mn]=E*Et/(E+Et)
            sig=str_-E*dep
            if commit: ep_p[:,gi,:]=epo+dep; e_max_t=max(e_max_t,float(np.max(eps)))
            dA=(H*t_el)[:,None]*w_fib[None,:]
            N_ax+=wg*np.sum(sig*dA,1); Mg=np.sum(-sig*yf*dA,1); M1+=wg*(L0*b1)*Mg; M2+=wg*(L0*b2)*Mg
            EA=np.sum(Etan*dA,1); ES=np.sum(-Etan*yf*dA,1); EI=np.sum(Etan*yf**2*dA,1)
            Kl[:,0,0]+=wg*EA/L0; Kl[:,0,1]+=wg*ES*b1; Kl[:,0,2]+=wg*ES*b2
            Kl[:,1,0]+=wg*ES*b1; Kl[:,2,0]+=wg*ES*b2
            Kl[:,1,1]+=wg*EI*(L0*b1*b1); Kl[:,1,2]+=wg*EI*(L0*b1*b2)
            Kl[:,2,1]+=wg*EI*(L0*b2*b1); Kl[:,2,2]+=wg*EI*(L0*b2*b2)
        B=np.zeros((M,3,6))
        B[:,0,0]=-c; B[:,0,1]=-s; B[:,0,3]=c; B[:,0,4]=s
        B[:,1,0]=-s/L; B[:,1,1]=c/L; B[:,1,2]=1; B[:,1,3]=s/L; B[:,1,4]=-c/L
        B[:,2,0]=-s/L; B[:,2,1]=c/L; B[:,2,3]=s/L; B[:,2,4]=-c/L; B[:,2,5]=1
        fl=np.stack([N_ax,M1,M2],1); fg_e=np.einsum('mji,mj->mi',B,fl)
        Ke=np.einsum('mki,mkl,mlj->mij',B,Kl,B); Q=(M1+M2)/L
        zv=np.stack([-s,c,np.zeros(M),s,-c,np.zeros(M)],1); rv=np.stack([-c,-s,np.zeros(M),c,s,np.zeros(M)],1)
        Ke+=(N_ax/L)[:,None,None]*np.einsum('mi,mj->mij',zv,zv)
        Ke-=(Q/L)[:,None,None]*(np.einsum('mi,mj->mij',rv,zv)+np.einsum('mi,mj->mij',zv,rv))
        dm=np.stack([3*i,3*i+1,3*i+2,3*j,3*j+1,3*j+2],1)
        fg=np.zeros(3*N); np.add.at(fg,dm,fg_e)
        K=sps.coo_matrix((Ke.ravel(),(np.repeat(dm,6,1).ravel(),np.tile(dm,(1,6)).ravel())),shape=(3*N,3*N)).tocsc()
        return fg, K
    u=np.zeros(3*N)
    for _ in range(steps):
        du_d=-D/steps; f,K=ev(u,False)
        u[free]+=spl.spsolve(K[free][:,free], -K[free,3*ifr].toarray().ravel()*du_d); u[3*ifr]+=du_d
        for _ in range(25):
            f,K=ev(u,False); res=f[free]
            if np.max(np.abs(res))<1e-3: break
            u[free]+=spl.spsolve(K[free][:,free], -res)
        f,K=ev(u,True)
    Fp=-f[3*ifr]; up=u.copy()
    Wc = float(np.max(nodes[:,1]+up[1::3]+0.5*t_node) - np.min(nodes[:,1]+up[1::3]-0.5*t_node))
    ud=[D]; uF=[Fp]
    for st in range(1,steps+1):
        du_d=+D/steps; f,K=ev(u,False)
        u[free]+=spl.spsolve(K[free][:,free], -K[free,3*ifr].toarray().ravel()*du_d); u[3*ifr]+=du_d
        for _ in range(20):
            f,K=ev(u,False); res=f[free]
            if np.max(np.abs(res))<1e-3: break
            u[free]+=spl.spsolve(K[free][:,free], -res)
        f,K=ev(u,True); dc=D*(1-st/steps); Fc=-f[3*ifr]
        if Fc<=0: ud.append(ud[-1]-uF[-1]/max(uF[-1]-Fc,1e-9)*(ud[-1]-dc)); uF.append(0.0); break
        ud.append(dc); uF.append(Fc)
    return dict(F=Fp, U=float(-np.trapezoid(uF,ud)), et=100*e_max_t, set=ud[-1], Wc=Wc, up=up)

def make_diadart_petg():
    n_cells, t_u, W0, neck_x, r_frac, p2x = 10, 0.70, 10.10, 0.42, 0.62, 0.32
    x_start, x_end = 194.85, 226.45
    L_coil = x_end - x_start; cell_L = L_coil / n_cells
    a = 0.5*(cell_L - neck_x); b = 0.5*(W0 - t_u)
    def bez_half(u):
        p0 = np.array([0.0, 0.0]); p1 = np.array([a*r_frac, b*0.42])
        p2 = np.array([a*p2x, b]); p3 = np.array([a, b])
        return ((1-u)**3)*p0 + 3*((1-u)**2)*u*p1 + 3*(1-u)*(u**2)*p2 + (u**3)*p3
    def build_graph(ns):
        nodes=[]; elems=[]; t_el=[]; coe=[]; jl=[]; jr=[]
        for k in range(n_cells):
            xc = x_start + (k+0.5)*cell_L
            if k==0: il=len(nodes); nodes.append([xc-a, 0.0])
            else:
                il=jr[-1]
                if neck_x > 0.01:
                    il2=len(nodes); nodes.append([xc-a, 0.0])
                    elems.append((il, il2)); t_el.append(max(t_u, 0.90)); coe.append(-1); il=il2
            ir=len(nodes); nodes.append([xc+a, 0.0]); jl.append(il); jr.append(ir)
            nh = ns // 2; pts_top = []
            for s_i in range(1, nh + 1):
                p = bez_half(s_i / nh); pts_top.append((xc - a + p[0], p[1]))
            for s_i in range(nh - 1, 0, -1):
                p = bez_half(s_i / nh); pts_top.append((xc + a - p[0], p[1]))
            pt=il; pb=il
            for (x, y) in pts_top:
                it=len(nodes); nodes.append([x,+y]); ib=len(nodes); nodes.append([x,-y])
                elems.append((pt, it)); t_el.append(t_u); coe.append(k)
                elems.append((pb, ib)); t_el.append(t_u); coe.append(k)
                pt=it; pb=ib
            elems.append((pt, ir)); t_el.append(t_u); coe.append(k)
            elems.append((pb, ir)); t_el.append(t_u); coe.append(k)
        return np.array(nodes), np.array(elems, dtype=int), np.array(t_el, dtype=float), np.array(coe), jl[0], jr[-1]

    nodes_fe, elems_fe, tel_fe, coe_fe, ib_fe, if_fe = build_graph(14)
    nodes_cad, elems_cad, tel_cad, _, _, _ = build_graph(22)
    segs = [LineString([(nodes_cad[i,0], YM+nodes_cad[i,1]), (nodes_cad[j,0], YM+nodes_cad[j,1])]).buffer(t/2.0, cap_style=1, quad_segs=10)
            for (i, j), t in zip(elems_cad, tel_cad)]
    hubs = [LineString([(x_start+(k+1)*cell_L-0.35, YM), (x_start+(k+1)*cell_L+0.35, YM)]).buffer(0.55, cap_style=1, quad_segs=10)
            for k in range(n_cells - 1)]

    # NEW: 9.90 mm wide (+/-4.95 mm) rail-straddling flat rear bolt-pusher bar!
    # Outer wings: 0.78 mm thick (X0..X0+0.78, clean 2-wall Arachne) with rounded front corners;
    # tapers cleanly from 1.25 mm central hub at |y|=0.95 -> 0.78 mm at |y|=1.90..4.95 for >= +0.20 mm compressed clearance!
    rear_bar = Polygon([
        (X0, YM - 4.95),
        (X0 + 0.58, YM - 4.95),
        (X0 + 0.78, YM - 4.65),
        (X0 + 0.78, YM - 1.90),
        (X0 + 1.25, YM - 0.95),
        (X0 + 1.25, YM + 0.95),
        (X0 + 0.78, YM + 1.90),
        (X0 + 0.78, YM + 4.65),
        (X0 + 0.58, YM + 4.95),
        (X0, YM + 4.95),
    ]).buffer(0.16, join_style=1).buffer(-0.16, join_style=1)

    hw = 9.40 / 2.0
    head_p = Polygon([
        (X_TIP, YM - 2.00), (X_TIP, YM + 2.00),
        (227.60, YM + hw - 0.25), (227.05, YM + hw), (226.70, YM + hw),
        (226.55, YM + hw - 0.40), (226.75, YM + 1.30), (226.05, YM + 0.85),
        (226.05, YM - 0.85), (226.75, YM - 1.30), (226.55, YM - hw + 0.40),
        (226.70, YM - hw), (227.05, YM - hw), (227.60, YM - hw + 0.25),
    ]).buffer(0.20, join_style=1).buffer(-0.20, join_style=1)

    poly = unary_union(segs + hubs + [rear_bar, head_p]).buffer(0).intersection(box(X0, YB0, X_TIP, YT0)).simplify(0.008, preserve_topology=True)
    assert poly.geom_type == 'Polygon' and poly.is_valid
    return nodes_fe, elems_fe, tel_fe, coe_fe, ib_fe, if_fe, poly, rear_bar

def make_diadart_pc():
    n_cells, W0, ta, tf, tj, neck_x, r_frac, p2x = 11, 10.30, 0.80, 0.48, 0.74, 0.35, 0.64, 0.30
    x_start, x_end = 194.75, 226.65
    L_coil = x_end - x_start; cell_L = L_coil / n_cells
    a = 0.5*(cell_L - neck_x); b = 0.5*(W0 - ta)
    def bez_half(u):
        p0 = np.array([0.0, 0.0]); p1 = np.array([a*r_frac, b*0.42])
        p2 = np.array([a*p2x, b]); p3 = np.array([a, b])
        return ((1-u)**3)*p0 + 3*((1-u)**2)*u*p1 + 3*(1-u)*(u**2)*p2 + (u**3)*p3
    def build_graph(ns):
        nodes=[]; elems=[]; t_el=[]; coe=[]; jl=[]; jr=[]
        for k in range(n_cells):
            xc = x_start + (k+0.5)*cell_L
            if k==0: il=len(nodes); nodes.append([xc-a, 0.0])
            else:
                il=jr[-1]
                if neck_x > 0.01:
                    il2=len(nodes); nodes.append([xc-a, 0.0])
                    elems.append((il, il2)); t_el.append(max(tj, 0.80)); coe.append(-1); il=il2
            ir=len(nodes); nodes.append([xc+a, 0.0]); jl.append(il); jr.append(ir)
            nh = ns // 2; pts_top = []
            for s_i in range(1, nh + 1):
                p = bez_half(s_i / nh); pts_top.append((xc - a + p[0], p[1], s_i / nh))
            for s_i in range(nh - 1, 0, -1):
                p = bez_half(s_i / nh); pts_top.append((xc + a - p[0], p[1], s_i / nh))
            pt=il; pb=il
            for (x, y, u_loc) in pts_top:
                it=len(nodes); nodes.append([x,+y]); ib=len(nodes); nodes.append([x,-y])
                s_fl = np.sin(np.pi * u_loc)**2
                t_lin = tj*(1-u_loc) + ta*u_loc
                t_here = t_lin*(1.0 - s_fl) + tf*s_fl
                elems.append((pt, it)); t_el.append(t_here); coe.append(k)
                elems.append((pb, ib)); t_el.append(t_here); coe.append(k)
                pt=it; pb=ib
            elems.append((pt, ir)); t_el.append(tj); coe.append(k)
            elems.append((pb, ir)); t_el.append(tj); coe.append(k)
        return np.array(nodes), np.array(elems, dtype=int), np.array(t_el, dtype=float), np.array(coe), jl[0], jr[-1]

    nodes_fe, elems_fe, tel_fe, coe_fe, ib_fe, if_fe = build_graph(14)
    nodes_cad, elems_cad, tel_cad, _, _, _ = build_graph(22)
    segs = [LineString([(nodes_cad[i,0], YM+nodes_cad[i,1]), (nodes_cad[j,0], YM+nodes_cad[j,1])]).buffer(t/2.0, cap_style=1, quad_segs=10)
            for (i, j), t in zip(elems_cad, tel_cad)]
    hubs = [LineString([(x_start+(k+1)*cell_L-0.30, YM), (x_start+(k+1)*cell_L+0.30, YM)]).buffer(0.45, cap_style=1, quad_segs=10)
            for k in range(n_cells - 1)]

    # NEW: 9.90 mm wide (+/-4.95 mm) slim 0.78 mm rail-glider rear bolt-pusher bar!
    rear_bar = Polygon([
        (X0, YM - 4.95),
        (X0 + 0.58, YM - 4.95),
        (X0 + 0.78, YM - 4.65),
        (X0 + 0.78, YM - 1.85),
        (X0 + 1.15, YM - 0.85),
        (X0 + 1.15, YM + 0.85),
        (X0 + 0.78, YM + 1.85),
        (X0 + 0.78, YM + 4.65),
        (X0 + 0.58, YM + 4.95),
        (X0, YM + 4.95),
    ]).buffer(0.16, join_style=1).buffer(-0.16, join_style=1)

    hw = 9.40 / 2.0
    head_p = Polygon([
        (X_TIP, YM - 2.00), (X_TIP, YM + 2.00),
        (227.80, YM + hw - 0.25), (227.30, YM + hw), (226.95, YM + hw),
        (226.80, YM + hw - 0.40), (227.00, YM + 1.15), (226.35, YM + 0.75),
        (226.35, YM - 0.75), (227.00, YM - 1.15), (226.80, YM - hw + 0.40),
        (226.95, YM - hw), (227.30, YM - hw), (227.80, YM - hw + 0.25),
    ]).buffer(0.18, join_style=1).buffer(-0.18, join_style=1)

    poly = unary_union(segs + hubs + [rear_bar, head_p]).buffer(0).intersection(box(X0, YB0, X_TIP, YT0)).simplify(0.008, preserve_topology=True)
    assert poly.geom_type == 'Polygon' and poly.is_valid
    return nodes_fe, elems_fe, tel_fe, coe_fe, ib_fe, if_fe, poly, rear_bar

def export_pair(poly, base_path):
    ext = np.array(poly.exterior.coords[:-1], dtype=np.float64)
    if not poly.exterior.is_ccw: ext = ext[::-1]
    rings = [ext.tolist()]
    for inter in poly.interiors:
        ic = np.array(inter.coords[:-1], dtype=np.float64)
        if inter.is_ccw: ic = ic[::-1]
        rings.append(ic.tolist())
    rm = manifold3d.CrossSection(rings).extrude(H).to_mesh()
    m = trimesh.Trimesh(vertices=np.array(rm.vert_properties[:, :3], dtype=np.float64),
                        faces=np.array(rm.tri_verts, dtype=np.int64), process=False)
    assert m.is_watertight, f"{base_path} not watertight!"
    m.export(base_path + ".stl")
    m90 = m.copy(); c = m90.bounds.mean(axis=0)
    m90.apply_transform(trimesh.transformations.translation_matrix([c[0], c[1], 0]) @
                        trimesh.transformations.rotation_matrix(np.pi/2.0, [0, 0, 1]) @
                        trimesh.transformations.translation_matrix([-c[0], -c[1], 0]))
    assert m90.is_watertight
    m90.export(base_path + "_rot90.stl")
    return m

fig, axes = plt.subplots(2, 2, figsize=(15, 7.5))
for row_i, (name, fn, nc, E, rho, syt, syc) in enumerate([
    ("DiaDart_PETG", make_diadart_petg, 10, 1950.0, 1.25e-3, 51.0, 62.0),
    ("DiaDart_PC",   make_diadart_pc,   11, 2310.0, 1.20e-3, 58.0, 78.0),
]):
    nodes, elems, tel, coe, ib, ifr, poly, rear_bar = fn()
    r = solve_ep(nodes, elems, tel, ib, ifr, 10.55, E, syt, syc)
    m = export_pair(poly, f"{OUT}/{name}")
    m_g = m.volume * rho
    v_id = np.sqrt(2.0*(r['U']*1e-3)/(m_g*1e-3))

    # Check outer gap between cells AND gap between cell #0 (compressed!) and rear_bar wings!
    pos = nodes + np.column_stack([r['up'][0::3], r['up'][1::3]])
    cps = [unary_union([LineString([pos[i],pos[j]]).buffer(t/2,cap_style=1,quad_segs=6)
                        for (i,j),t,c in zip(elems,tel,coe) if c==k]) for k in range(nc)]
    clip_t = box(180, 1.3, 240, 10)
    og = min(cps[k].intersection(clip_t).distance(cps[k+1].intersection(clip_t)) for k in range(nc-1))

    # Shift rear_bar to y_rel (subtract YM) and test distance to cell #0 for |y| >= 2.2 (outer wings)
    from shapely.affinity import translate
    rb_rel = translate(rear_bar, yoff=-YM)
    rb_wing = rb_rel.intersection(box(X0 - 1, 2.2, X0 + 5, 10))
    c0_wing = cps[0].intersection(box(X0 - 1, 2.2, X0 + 10, 10))
    tail_c0_gap = rb_wing.distance(c0_wing)
    if tail_c0_gap == 0:
        tail_c0_gap = -np.sqrt(rb_wing.intersection(c0_wing).area)

    print(f"{name:14s}: ext={np.round(m.extents,2).tolist()} m={m_g:.3f}g | F={r['F']:.1f}N U={r['U']:.1f} "
          f"et={r['et']:.2f}% set={r['set']:.2f} Wc={r['Wc']:.2f} outG={og:+.2f} tail_c0_gap={tail_c0_gap:+.2f} vid={v_id:.2f}m/s")

    ax1, ax2 = axes[row_i]
    xe, ye = poly.exterior.xy
    ax1.fill(xe, np.array(ye)-YM, color='darkorange' if row_i==0 else 'teal', alpha=0.75, edgecolor='black', lw=0.7)
    for inter in poly.interiors:
        xi, yi = inter.xy; ax1.fill(xi, np.array(yi)-YM, color='white', edgecolor='black', lw=0.7)
    ax1.axhline(+4.20, color='r', ls='--', lw=0.9, label='Mag catch hole +/-4.20mm')
    ax1.axhline(-4.20, color='r', ls='--', lw=0.9)
    ax1.set_aspect('equal'); ax1.grid(True, alpha=0.3); ax1.legend(loc='upper right', fontsize=8)
    ax1.set_title(f"{name} Uncompressed (rear bar 9.90mm straddles 8.40mm hole! m={m_g:.3f}g)")

    all_c = unary_union(cps + [rb_rel] + [LineString([pos[i],pos[j]]).buffer(t/2,cap_style=1,quad_segs=6)
                                          for (i,j),t,c in zip(elems,tel,coe) if c==-1])
    for g in ([all_c] if all_c.geom_type=='Polygon' else list(all_c.geoms)):
        xc, yc = g.exterior.xy
        ax2.fill(xc, yc, color='steelblue', alpha=0.75, edgecolor='navy', lw=0.7)
        for inter in g.interiors:
            xi, yi = inter.xy; ax2.fill(xi, yi, color='white', edgecolor='navy', lw=0.7)
    ax2.axhline(+5.575, color='r', ls='--'); ax2.axhline(-5.575, color='r', ls='--')
    ax2.set_aspect('equal'); ax2.grid(True, alpha=0.3)
    ax2.set_title(f"{name} Compressed D=10.55mm (tail-to-cell0 gap={tail_c0_gap:+.2f}mm, outG={og:+.2f}mm, vid={v_id:.2f}m/s)")

plt.tight_layout()
plt.savefig(f"{OUT}/diadart_wide_tail_verify.png", dpi=150)

# =============================================================================
# 2. Object_1_mag_upright.stl with 0.45mm x 45 deg internal anti-snag chamfers
#    on BOTH the upper (dx=7.00) and lower (dx=12.00) inside edges of the catch hole!
#    Preserves 100% of the outer 8.40x5.00mm catch pocket + crisp 0.55mm outer catch lip!
# =============================================================================
def tm_to_m(mesh):
    return manifold3d.Manifold(manifold3d.Mesh(
        vert_properties=np.ascontiguousarray(mesh.vertices, dtype=np.float32),
        tri_verts=np.ascontiguousarray(mesh.faces, dtype=np.uint32)
    ))
def m_to_tm(mf):
    rm = mf.to_mesh()
    return trimesh.Trimesh(vertices=np.array(rm.vert_properties[:, :3], dtype=np.float64),
                           faces=np.array(rm.tri_verts, dtype=np.int64), process=False)
def box_m(x0, x1, y0, y1, z0, z1):
    return manifold3d.Manifold.cube([x1-x0, y1-y0, z1-z0], False).translate([x0, y0, z0])

base_mag = "/home/rob/.gemini/antigravity-cli/brain/16cb4462-544b-4896-b7f7-443113d0f586/scratch/straight_build"
mag_orig = trimesh.load(f"{base_mag}/051_Object_1_0.stl")
x0 = mag_orig.bounds[0][0]; yc = 0.5*(mag_orig.bounds[0][1]+mag_orig.bounds[1][1]); z0 = mag_orig.bounds[0][2]
mag_loc = mag_orig.copy(); mag_loc.apply_translation([-x0, -yc, -z0])
M = tm_to_m(mag_loc)

eps = 0.005
# Existing #10 rubber band pocket + barb + widened side grooves (identical to previous build)
for sgn in (+1, -1):
    def ybox(dx0, dx1, y_in, y_out, dz0, dz1):
        ya, yb = sorted([sgn*y_in, sgn*y_out])
        return box_m(dx0, dx1, ya, yb, dz0, dz1)
    M = M + ybox(-eps, 1.55, 7.15, 8.00 + eps, 10.30, 23.50)
    M = M - ybox(-0.2, 1.40, 5.20, 7.15, 10.30 - eps, 23.50 + eps)
    for (g0, g1) in [(7.90 - eps, 10.30), (23.50, 25.90 + eps)]:
        M = M - ybox(-0.2, 1.40, 5.20, 8.20, g0, g1)
        M = M - ybox(1.38, 5.65, 6.50, 8.20, g0, g1)
    prof = [(-eps, 6.75), (0.40, 6.75), (0.80, 7.15), (0.80, 8.00 + eps), (-eps, 8.00 + eps)]
    if sgn < 0: prof = [(p[0], -p[1]) for p in prof][::-1]
    barb = manifold3d.CrossSection([prof]).extrude(23.50 - 10.30).translate([0.0, 0.0, 10.30])
    M = M + barb

# NEW: 0.45 mm x 45 deg internal anti-snag chamfers on the inside upper (dx=7.00) & lower (dx=12.00)
# edges of the catch hole (dy in [-4.20, +4.20], dz=0.55..1.00).
# Extrude in Y by 8.40 mm (rotate 2D (dx, dz) prism so extrusion axis is Y in [-4.20, +4.20]).
def xz_prism_y(pts_xz, y0, y1):
    # Ensure CCW winding for manifold3d.CrossSection!
    p = np.array(pts_xz, dtype=np.float64)
    area2 = np.sum(p[:,0] * np.roll(p[:,1], -1) - np.roll(p[:,0], -1) * p[:,1])
    if area2 < 0:
        pts_xz = list(reversed(pts_xz))
    cs = manifold3d.CrossSection([pts_xz])
    m = cs.extrude(y1 - y0).rotate([90.0, 0.0, 0.0]).translate([0.0, y1, 0.0])
    assert m.status() == manifold3d.Error.NoError and m.volume() > 0.01
    return m

# Upper inside chamfer at dx=7.00: cuts triangle (6.50, 1.05), (7.05, 1.05), (7.05, 0.50) -> 45 deg ramp from (7.00, 0.55) to (6.55, 1.00)
chamf_top = xz_prism_y([(6.50, 1.05), (7.05, 1.05), (7.05, 0.50)], -4.20, +4.20)
# Lower inside chamfer at dx=12.00: cuts triangle (11.95, 0.50), (11.95, 1.05), (12.50, 1.05) -> 45 deg ramp from (12.00, 0.55) to (12.45, 1.00)
chamf_bot = xz_prism_y([(11.95, 0.50), (11.95, 1.05), (12.50, 1.05)], -4.20, +4.20)

M = M - chamf_top - chamf_bot
M = M ^ box_m(0.0, 97.40, -8.00, 8.00, 0.0, 38.60)
assert M.status() == manifold3d.Error.NoError
mag_mod_loc = m_to_tm(M)
assert mag_mod_loc.is_watertight
print("MAG watertight:", mag_mod_loc.is_watertight, "vol:", round(mag_mod_loc.volume, 2))

R_up = np.array([[0,0,1,0],[0,-1,0,0],[1,0,0,0],[0,0,0,1]], dtype=np.float64)
mag_upright = mag_mod_loc.copy()
mag_upright.apply_transform(R_up)
mag_upright.apply_translation([-0.5*(mag_upright.bounds[0][0]+mag_upright.bounds[1][0]),
                               -0.5*(mag_upright.bounds[0][1]+mag_upright.bounds[1][1]),
                               -mag_upright.bounds[0][2]])
assert mag_upright.is_watertight
mag_upright.export(f"{OUT}/Object_1_mag_upright.stl")
print("Exported upright MAG:", np.round(mag_upright.extents, 3).tolist())

# Plot zoomed midplane of Object_1 catch hole (stock vs new internal 45 deg chamfers)
fig2, ax = plt.subplots(figsize=(8, 4.5))
for m, col, ls, lbl in [(mag_loc, 'gray', '--', 'Stock 90 deg sharp inside lip'), (mag_mod_loc, 'blue', '-', 'New 0.45mm x 45 deg internal chamfer')]:
    sec = m.section(plane_origin=[0, 0, 0], plane_normal=[0, 1, 0])
    first = True
    for ent in sec.entities:
        p = sec.vertices[ent.points]
        ax.plot(p[:,0], p[:,2], color=col, ls=ls, lw=1.8, label=lbl if first else None)
        first = False
ax.set_xlim(4.5, 15.0); ax.set_ylim(-0.4, 2.2)
ax.set_aspect('equal'); ax.grid(True, alpha=0.3); ax.legend(loc='upper right')
ax.set_xlabel('dx along magazine (0 = top feed lips -> 97.4 = base)'); ax.set_ylabel('dz (0 = outside, 1 = inside cavity)')
ax.set_title('Object_1 Catch Hole Midplane (dy=0): Crisp 0.55mm Outer Catch Lip + 45 deg Inside Ramps')
plt.tight_layout()
plt.savefig(f"{OUT}/mag_hole_chamfer_verify.png", dpi=150)
print("Saved verification plots!")
