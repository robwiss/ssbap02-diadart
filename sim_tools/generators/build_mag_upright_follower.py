import os, numpy as np, trimesh, manifold3d, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

base = "/home/rob/.gemini/antigravity-cli/brain/16cb4462-544b-4896-b7f7-443113d0f586/scratch/straight_build"
out_dir = "/home/rob/.gemini/antigravity-cli/brain/16cb4462-544b-4896-b7f7-443113d0f586/scratch/mag_upgrade"
os.makedirs(out_dir, exist_ok=True)

def tm_to_m(mesh):
    return manifold3d.Manifold(manifold3d.Mesh(
        vert_properties=np.ascontiguousarray(mesh.vertices, dtype=np.float32),
        tri_verts=np.ascontiguousarray(mesh.faces, dtype=np.uint32)
    ))

def m_to_tm(mf):
    rm = mf.to_mesh()
    m = trimesh.Trimesh(vertices=np.array(rm.vert_properties[:, :3], dtype=np.float64),
                        faces=np.array(rm.tri_verts, dtype=np.int64), process=False)
    return m

def box_m(x0, x1, y0, y1, z0, z1):
    return manifold3d.Manifold.cube([x1-x0, y1-y0, z1-z0], False).translate([x0, y0, z0])

mag_orig = trimesh.load(f"{base}/051_Object_1_0.stl")
x0 = mag_orig.bounds[0][0]
yc = 0.5*(mag_orig.bounds[0][1] + mag_orig.bounds[1][1])
z0 = mag_orig.bounds[0][2]

mag_loc = mag_orig.copy()
mag_loc.apply_translation([-x0, -yc, -z0])
M = tm_to_m(mag_loc)

eps = 0.005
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
    if sgn < 0:
        prof = [(p[0], -p[1]) for p in prof][::-1]
    cs = manifold3d.CrossSection([prof])
    barb = cs.extrude(23.50 - 10.30).translate([0.0, 0.0, 10.30])
    M = M + barb

M = M ^ box_m(0.0, 97.40, -8.00, 8.00, 0.0, 38.60)
assert M.status() == manifold3d.Error.NoError
mag_mod_loc = m_to_tm(M)
print("MAG watertight:", mag_mod_loc.is_watertight, "vol:", round(mag_mod_loc.volume, 1), "bounds:", np.round(mag_mod_loc.bounds, 3).tolist())
assert mag_mod_loc.is_watertight

R_up = np.array([
    [0,  0, 1, 0],
    [0, -1, 0, 0],
    [1,  0, 0, 0],
    [0,  0, 0, 1]
], dtype=np.float64)
mag_upright = mag_mod_loc.copy()
mag_upright.apply_transform(R_up)
mag_upright.apply_translation([-0.5*(mag_upright.bounds[0][0]+mag_upright.bounds[1][0]),
                               -0.5*(mag_upright.bounds[0][1]+mag_upright.bounds[1][1]),
                               -mag_upright.bounds[0][2]])
assert mag_upright.is_watertight
mag_upright.export(f"{out_dir}/Object_1_mag_upright.stl")
print("Exported upright MAG:", np.round(mag_upright.bounds, 3).tolist(), "ext:", np.round(mag_upright.extents, 3).tolist())

fol_orig = trimesh.load(f"{base}/050_Object_1_0.stl")
fx0 = fol_orig.bounds[0][0]; fyc = 0.5*(fol_orig.bounds[0][1]+fol_orig.bounds[1][1]); fz0 = fol_orig.bounds[0][2]
fol_loc = fol_orig.copy()
fol_loc.apply_translation([-fx0, -fyc, -fz0])
MF = tm_to_m(fol_loc)
for (s0, s1, z_bot) in [(10.30, 12.50, 2.00), (28.10, 30.30, 1.50)]:
    MF = MF - box_m(s0, s1, -5.70, 5.70, -0.2, z_bot)
    MF = MF - box_m(s0, s1,  4.20,  5.70, -0.2, 7.20)
    MF = MF - box_m(s0, s1, -5.70, -4.20, -0.2, 7.20)
assert MF.status() == manifold3d.Error.NoError
fol_mod = m_to_tm(MF)
assert fol_mod.is_watertight
fol_mod.apply_translation([fx0, fyc, fz0])
fol_mod.export(f"{out_dir}/Object_1_follower_wide.stl")
print("Exported upgraded FOLLOWER:", np.round(fol_mod.bounds, 3).tolist(), "ext:", np.round(fol_mod.extents, 3).tolist())

fig, axes = plt.subplots(2, 3, figsize=(16, 10))
def plot_cmp(ax, m_old, m_new, origin, normal, idx, title, xlim=None, ylim=None):
    for m, col, lw, lbl in [(m_old, 'gray', 1.2, 'Stock'), (m_new, 'blue', 1.8, 'New')]:
        sec = m.section(plane_origin=origin, plane_normal=normal)
        if sec is None: continue
        first = True
        for ent in sec.entities:
            p = sec.vertices[ent.points]
            ax.plot(p[:,idx[0]], p[:,idx[1]], color=col, lw=lw, ls='--' if col=='gray' else '-',
                    label=lbl if first else None)
            first = False
    ax.set_aspect('equal'); ax.grid(True, alpha=0.3); ax.set_title(title, fontsize=10); ax.legend(fontsize=8)
    if xlim: ax.set_xlim(xlim)
    if ylim: ax.set_ylim(ylim)

plot_cmp(axes[0,0], mag_loc, mag_mod_loc, [0,0,17.0], [0,0,1], (0,1),
         "MAG Z=17 mid-flap (dx vs +dy): 1.95mm Pocket + Barb", xlim=(-0.3, 6.5), ylim=(3.2, 8.5))
plot_cmp(axes[0,1], mag_loc, mag_mod_loc, [0.8,0,0], [1,0,0], (1,2),
         "MAG dx=0.8 (Y vs Z): Top channel & entry grooves", xlim=(3.0, 8.6), ylim=(6, 28))
plot_cmp(axes[0,2], mag_loc, mag_mod_loc, [0,7.0,0], [0,1,0], (0,2),
         "MAG dy=+7.0 (dx vs dz): Side grooves (1.4 -> 2.4mm)", xlim=(-0.5, 10), ylim=(6, 28))

sec_bed = mag_upright.section(plane_origin=[0,0,0.05], plane_normal=[0,0,1])
for ent in sec_bed.entities:
    p = sec_bed.vertices[ent.points]
    axes[1,0].plot(p[:,0], p[:,1], 'g-', lw=1.6)
axes[1,0].set_aspect('equal'); axes[1,0].grid(True, alpha=0.3)
p2d, _ = sec_bed.to_2D()
axes[1,0].set_title(f"Upright MAG Layer 1 (Z=0.05, A={p2d.area:.1f} mm^2)")

fol_mod_loc = fol_mod.copy(); fol_mod_loc.apply_translation([-fx0, -fyc, -fz0])
plot_cmp(axes[1,1], fol_loc, fol_mod_loc, [0,0,3.5], [0,0,1], (0,1),
         "FOLLOWER Z=3.5 (+Y side grooves: 1.2 -> 2.2mm)", xlim=(8, 33), ylim=(3.5, 8.0))
plot_cmp(axes[1,2], fol_loc, fol_mod_loc, [0,0,0], [0,1,0], (0,2),
         "FOLLOWER Y=0 bottom band slots (X vs Z)", xlim=(8, 33), ylim=(-0.5, 7.5))

plt.tight_layout()
out_img = f"{out_dir}/mag_upgrade_verify.png"
plt.savefig(out_img, dpi=150)
print("Saved", out_img)