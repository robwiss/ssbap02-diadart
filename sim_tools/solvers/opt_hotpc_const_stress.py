import numpy as np, scipy.sparse as sps, scipy.sparse.linalg as spl
from shapely.geometry import LineString, box
from shapely.ops import unary_union

H = 4.0
E_pc, rho_pc, syt_pc, syc_pc = 2310.0, 1.20e-3, 58.0, 78.0

def make_const_stress_dia(n_cells, W0, t_apex, t_junc, t_min=0.44, p_exp=0.50, neck_x=0.35,
                          r_frac=0.64, p2x=0.30, ns=16, x_start=194.70, x_end=227.00):
    L_coil = x_end - x_start
    cell_L = L_coil / n_cells
    a = 0.5*(cell_L - neck_x); b = 0.5*(W0 - t_apex)
    def bez_half(u):
        p0 = np.array([0.0, 0.0]); p1 = np.array([a*r_frac, b*0.42])
        p2 = np.array([a*p2x, b]); p3 = np.array([a, b])
        return ((1-u)**3)*p0 + 3*((1-u)**2)*u*p1 + 3*(1-u)*(u**2)*p2 + (u**3)*p3
    def t_of_y(ym):
        y_inf = 0.5 * b
        if ym >= y_inf:
            frac = min(1.0, max(0.0, (ym - y_inf) / y_inf))
            return max(t_min, t_apex * (frac ** p_exp))
        else:
            frac = min(1.0, max(0.0, (y_inf - ym) / y_inf))
            return max(t_min, t_junc * (frac ** p_exp))
    nodes=[]; elems=[]; t_el=[]; coe=[]; jl=[]; jr=[]
    for k in range(n_cells):
        xc = x_start + (k+0.5)*cell_L
        if k==0: il=len(nodes); nodes.append([xc-a, 0.0])
        else:
            il=jr[-1]
            if neck_x > 0.01:
                il2=len(nodes); nodes.append([xc-a, 0.0])
                elems.append((il, il2)); t_el.append(max(t_junc, 0.85)); coe.append(-1); il=il2
        ir=len(nodes); nodes.append([xc+a, 0.0]); jl.append(il); jr.append(ir)
        nh = ns // 2; pts_top = []
        for s_i in range(1, nh + 1):
            p = bez_half(s_i / nh); pts_top.append((xc - a + p[0], p[1]))
        for s_i in range(nh - 1, 0, -1):
            p = bez_half(s_i / nh); pts_top.append((xc + a - p[0], p[1]))
        pt=il; pb=il
        for (x, y) in pts_top:
            ym = 0.5 * (abs(nodes[pt][1]) + abs(y))
            t_here = t_of_y(ym)
            it=len(nodes); nodes.append([x,+y]); ib=len(nodes); nodes.append([x,-y])
            elems.append((pt, it)); t_el.append(t_here); coe.append(k)
            elems.append((pb, ib)); t_el.append(t_here); coe.append(k)
            pt=it; pb=ib
        ym = 0.5 * abs(nodes[pt][1])
        t_here = t_of_y(ym)
        elems.append((pt, ir)); t_el.append(t_here); coe.append(k)
        elems.append((pb, ir)); t_el.append(t_here); coe.append(k)
    return np.array(nodes), np.array(elems, dtype=int), np.array(t_el, dtype=float), np.array(coe), jl[0], jr[-1]

def solve_ep(nodes, elems, t_el, ib, ifr, D=10.55, steps=80):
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
            epo=ep_p[:,gi,:]; str_=E_pc*(eps-epo); Et=E_pc*0.02
            syp=syt_pc+Et*np.maximum(0.0,epo); syn=-syc_pc+Et*np.minimum(0.0,epo)
            dep=np.zeros_like(eps); Etan=np.full_like(eps,E_pc)
            mp=str_>syp; mn=str_<syn
            if np.any(mp): dep[mp]=(str_[mp]-syp[mp])/(E_pc+Et); Etan[mp]=E_pc*Et/(E_pc+Et)
            if np.any(mn): dep[mn]=(str_[mn]-syn[mn])/(E_pc+Et); Etan[mn]=E_pc*Et/(E_pc+Et)
            sig=str_-E_pc*dep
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
    def step_nr(u, du_d):
        f,K=ev(u,False)
        du = spl.spsolve(K[free][:,free], -K[free,3*ifr].toarray().ravel()*du_d)
        u[free] += du; u[3*ifr] += du_d
        for _ in range(30):
            f,K=ev(u,False); res=f[free]
            r0 = np.max(np.abs(res))
            if r0 < 1e-3: break
            du = spl.spsolve(K[free][:,free], -res)
            # Backtracking line search for rock-solid convergence!
            alpha = 1.0
            for _ls in range(6):
                u_try = u.copy(); u_try[free] += alpha * du
                f_try, _ = ev(u_try, False)
                if np.max(np.abs(f_try[free])) < r0 or alpha < 0.05:
                    u = u_try; break
                alpha *= 0.5
        f,K = ev(u,True)
        return u, f
    for _ in range(steps):
        u, f = step_nr(u, -D/steps)
    Fp=-f[3*ifr]; up=u.copy()
    Wc = float(np.max(nodes[:,1]+up[1::3]+0.5*t_node) - np.min(nodes[:,1]+up[1::3]-0.5*t_node))
    ud=[D]; uF=[Fp]
    for st in range(1,steps+1):
        u, f = step_nr(u, +D/steps)
        dc=D*(1-st/steps); Fc=-f[3*ifr]
        if Fc<=0: ud.append(ud[-1]-uF[-1]/max(uF[-1]-Fc,1e-9)*(ud[-1]-dc)); uF.append(0.0); break
        ud.append(dc); uF.append(Fc)
    return dict(F=Fp, U=float(-np.trapezoid(uF,ud)), et=100*e_max_t, set=ud[-1], Wc=Wc, up=up)

if __name__ == "__main__":
    print(f"{'Config (Const-Stress sqrt)':34s} | {'m_est':6s} | {'F(N)':5s} | {'U_rec':6s} | {'et%':5s} | {'set':5s} | {'Wc':5s} | {'outG':6s} | {'v_id':6s} | {'v_real~':7s}")
    print("-"*112)
    for (nc, W0, ta, tj, tm, nx) in [
        (10, 10.45, 0.86, 0.86, 0.44, 0.35),
        (10, 10.45, 0.90, 0.90, 0.44, 0.35),
        (10, 10.50, 0.94, 0.94, 0.44, 0.35),
        (10, 10.50, 0.98, 0.98, 0.44, 0.35),
        (10, 10.55, 1.02, 1.02, 0.44, 0.35),
        (9,  10.45, 0.86, 0.86, 0.44, 0.38),
        (9,  10.50, 0.90, 0.90, 0.44, 0.38),
        (9,  10.50, 0.94, 0.94, 0.44, 0.38),
        (9,  10.50, 0.98, 0.98, 0.44, 0.38),
        (8,  10.50, 0.90, 0.90, 0.44, 0.40),
        (8,  10.55, 0.94, 0.94, 0.44, 0.40),
    ]:
        nodes, elems, tel, coe, ib, ifr = make_const_stress_dia(nc, W0, ta, tj, tm, 0.50, neck_x=nx)
        r = solve_ep(nodes, elems, tel, ib, ifr, D=10.55, steps=70)
        L_el = np.hypot(nodes[elems[:,1],0]-nodes[elems[:,0],0], nodes[elems[:,1],1]-nodes[elems[:,0],1])
        coil_area = float(np.sum(L_el * tel))
        m_est = (coil_area + 21.0) * H * rho_pc
        vid = np.sqrt(2.0*(r['U']*1e-3)/(m_est*1e-3))
        vreal = vid * 0.923
        pos = nodes + np.column_stack([r['up'][0::3], r['up'][1::3]])
        cps = [unary_union([LineString([pos[i],pos[j]]).buffer(t/2,cap_style=1,quad_segs=4)
                            for (i,j),t,c in zip(elems,tel,coe) if c==k]) for k in range(nc)]
        clip_t = box(180, 1.3, 240, 10)
        og = 99.0
        for k in range(nc-1):
            p1 = cps[k].intersection(clip_t); p2 = cps[k+1].intersection(clip_t)
            d = p1.distance(p2)
            og = min(og, -np.sqrt(p1.intersection(p2).area) if d==0 else d)
        cfg = f"{nc:2d}c W={W0:.2f} ta={ta:.2f} tj={tj:.2f} tm={tm:.2f}"
        print(f"{cfg:34s} | {m_est:5.3f}g | {r['F']:5.1f} | {r['U']:6.1f} | {r['et']:5.2f} | {r['set']:5.2f} | {r['Wc']:5.2f} | {og:+6.2f} | {vid:6.2f} | {vreal:6.2f}")
