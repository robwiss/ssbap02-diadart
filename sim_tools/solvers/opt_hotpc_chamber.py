import numpy as np, scipy.sparse as sps, scipy.sparse.linalg as spl
from shapely.geometry import LineString, box
from shapely.ops import unary_union
import sys
sys.path.insert(0, '/home/rob/.gemini/antigravity-cli/brain/16cb4462-544b-4896-b7f7-443113d0f586/scratch/mag_catch_fix')
import opt_hotpc_const_stress as cs

H = 4.0
E_pc, rho_pc, syt_pc, syc_pc = 2310.0, 1.20e-3, 58.0, 78.0

def solve_ep_chamber(nodes, elems, t_el, ib, ifr, D=10.55, steps=65, W_ch=11.15, Fy_mid=0.30, k_wall=200.0):
    """2D corotational elastic-plastic beam-network solver INSIDE real Object_17 chamber walls (|y| <= W_ch/2)
    with a deliberate Fy_mid=0.30 N lateral imperfection kick! Measures exact wall normal force Fw,
    exact peak tensile strain et%, exact recoverable energy U_rec (and friction-adjusted U_net for mu=0.28)."""
    N = len(nodes); M = len(elems)
    dx0 = nodes[elems[:,1],0]-nodes[elems[:,0],0]; dy0 = nodes[elems[:,1],1]-nodes[elems[:,0],1]
    L0 = np.hypot(dx0, dy0); th0 = np.arctan2(dy0, dx0)
    n_fib = 9; s_fib = np.linspace(-0.5,0.5,n_fib)
    w_fib = np.ones(n_fib); w_fib[0]=0.5; w_fib[-1]=0.5; w_fib /= w_fib.sum()
    xi_gp = np.array([0.5-0.5/np.sqrt(3), 0.5+0.5/np.sqrt(3)]); w_gp = np.array([0.5,0.5])
    ep_p = np.zeros((M,2,n_fib)); e_max_t=0.0
    fixed = np.array([3*ib,3*ib+1,3*ib+2, 3*ifr,3*ifr+1,3*ifr+2], dtype=int)
    free = np.setdiff1d(np.arange(3*N), fixed)

    xm = 0.5 * (nodes[ib,0] + nodes[ifr,0])
    cl_nodes = np.where(np.abs(nodes[:,1]) < 1e-6)[0]
    i_mid = cl_nodes[np.argmin(np.abs(nodes[cl_nodes,0] - xm))]
    f_ext = np.zeros(3*N); f_ext[3*i_mid + 1] = Fy_mid

    t_node = np.zeros(N)
    for k,(i,j) in enumerate(elems): t_node[i]=max(t_node[i],t_el[k]); t_node[j]=max(t_node[j],t_el[k])
    y_lim = 0.5 * W_ch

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

        # Chamber wall penalty contact at |y_outer| > W_ch/2
        yn = nodes[:,1] + u[1::3]
        pen_top = np.maximum(0.0, yn + 0.5*t_node - y_lim)
        pen_bot = np.maximum(0.0, -y_lim - (yn - 0.5*t_node))
        fw_y = k_wall * (pen_top - pen_bot)
        fg[1::3] += fw_y
        kw_diag = np.zeros(3*N)
        kw_diag[1::3] = k_wall * ((pen_top > 0) | (pen_bot > 0)).astype(float)
        K = sps.coo_matrix((Ke.ravel(),(np.repeat(dm,6,1).ravel(),np.tile(dm,(1,6)).ravel())),shape=(3*N,3*N)).tocsc() + sps.diags(kw_diag, format='csc')
        return fg - f_ext, K, float(np.sum(np.abs(fw_y)))

    u=np.zeros(3*N)
    def step_nr(u, du_d):
        f,K,_=ev(u,False)
        du = spl.spsolve(K[free][:,free], -K[free,3*ifr].toarray().ravel()*du_d)
        u[free] += du; u[3*ifr] += du_d
        for _ in range(35):
            f,K,_=ev(u,False); res=f[free]
            r0 = np.max(np.abs(res))
            if r0 < 1e-3: break
            du = spl.spsolve(K[free][:,free], -res)
            alpha = 1.0
            for _ls in range(6):
                u_try = u.copy(); u_try[free] += alpha * du
                f_try,_,_ = ev(u_try, False)
                if np.max(np.abs(f_try[free])) < r0 or alpha < 0.05:
                    u = u_try; break
                alpha *= 0.5
        f,K,fw = ev(u,True)
        return u, f, fw

    fw_max = 0.0
    for _ in range(steps):
        u, f, fw = step_nr(u, -D/steps)
        fw_max = max(fw_max, fw)
    Fp=-f[3*ifr]; up=u.copy()
    ud=[D]; uF=[Fp]; uFw=[fw]
    for st in range(1,steps+1):
        u, f, fw = step_nr(u, +D/steps)
        dc=D*(1-st/steps); Fc=-f[3*ifr]
        if Fc<=0:
            frac = uF[-1]/max(uF[-1]-Fc,1e-9)
            ud.append(ud[-1]-frac*(ud[-1]-dc)); uF.append(0.0); uFw.append(0.0); break
        ud.append(dc); uF.append(Fc); uFw.append(fw)
    U_rec = float(-np.trapezoid(uF, ud))
    # Work lost to chamber wall friction (mu=0.28, average node slides ~0.5*d)
    W_fric = float(-0.28 * 0.5 * np.trapezoid(uFw, ud))
    return dict(F=Fp, U=U_rec, W_fric=W_fric, Fw_max=fw_max, et=100*e_max_t, set=ud[-1], up=up)

