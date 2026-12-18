"""Parallel Monte Carlo robustness check across friction mu in [0.06, 0.12, 0.20] and barrel widths [12.0, 12.4, 14.0]
using multiprocessing so all 36 runs finish in ~30 seconds!
"""
import sys, numpy as np
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, '/home/rob/.gemini/antigravity-cli/brain/16cb4462-544b-4896-b7f7-443113d0f586/scratch')

s1 = open('/home/rob/.gemini/antigravity-cli/brain/16cb4462-544b-4896-b7f7-443113d0f586/scratch/sim_sideways.py').read().split('print(f"{\'Case\':44s}')[0]
ns1 = {}; exec(s1, ns1)
sim_unconstrained = ns1['sim_unconstrained']

s2 = open('/home/rob/.gemini/antigravity-cli/brain/16cb4462-544b-4896-b7f7-443113d0f586/scratch/test_straight_springs.py').read().split('print("=== PART 1')[0]
ns2 = {}; exec(s2, ns2)
make_8L = ns2['make_8L_meander']
make_c2 = ns2['make_c2_symmetric_meander']

def run_one(args):
    name, kind_id, bw, mu = args
    if kind_id == 0:
        X, tn, kinds, rc, iyb, _, _ = make_8L(1.25, 0.86, 8, front_center=False, y_back_top=204.2)
    elif kind_id == 1:
        X, tn, kinds, rc, iyb, _, _ = make_8L(1.25, 0.86, 8, front_center=True,  y_back_top=204.2)
    elif kind_id == 2:
        X, tn, kinds, rc, iyb, _, _ = make_8L(1.25, 0.86, 8, front_center=True,  y_back_top=207.4)
    elif kind_id == 3:
        X, tn, kinds, rc, iyb, _, _ = make_c2(1.28, 0.86, 8, rear_pad_half=3.0)
    elif kind_id == 4:
        X, tn, kinds, rc, iyb, _, _ = make_8L(1.35, 0.86, 8, front_center=True,  y_back_top=204.2)
    r = sim_unconstrained(X, tn, kinds, iyb, 10.55, 1950, 1.25e-3, barrel_width=bw, barrel_len=36.5, wall_mu=mu)
    return (name, bw, mu, r['vx'], abs(r['traj']), abs(r['yaw']), abs(r['rev_s']))

if __name__ == '__main__':
    designs = [
        ("8L 1.25/0.86 TopHead (current)",     0),
        ("8L 1.25/0.86 CenterHead",            1),
        ("8L 1.25/0.86 CenterHead + FullBack", 2),
        ("C2-9L 1.28/0.86 CenterHead",         3),
        ("8L 1.35/0.86 CenterHead (Hot)",      4),
    ]
    bws = [12.0, 12.4, 14.0]
    mus = [0.06, 0.12, 0.20]
    jobs = [(name, kid, bw, mu) for name, kid in designs for bw in bws for mu in mus]
    with ProcessPoolExecutor(max_workers=8) as ex:
        results = list(ex.map(run_one, jobs))

    print(f"{'Design':35s} | {'BW':>4s} | {'avg_vx':>6s} | {'avg|tr|':>7s} | {'avg|yw|':>7s} | {'avg|sp|':>7s} | {'max|sp|':>7s}")
    print("-" * 92)
    for name, kid in designs:
        for bw in bws:
            sub = [x for x in results if x[0] == name and x[1] == bw]
            vxs = [x[3] for x in sub]; trs = [x[4] for x in sub]; yws = [x[5] for x in sub]; sps_ = [x[6] for x in sub]
            print(f"{name:35s} | {bw:4.1f} | {np.mean(vxs):6.2f} | {np.mean(trs):6.1f}d | {np.mean(yws):6.1f}d | {np.mean(sps_):6.1f}r | {np.max(sps_):6.1f}r")
