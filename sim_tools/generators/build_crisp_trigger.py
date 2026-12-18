"""Build Object_2_crisp_trigger.stl (v2: positive-lock 12.5 deg undercut + full stock hook height + full sub-floor relief):
- Preserves stock 049_Assembly_1.stl Z-chamfers, pin boss, and rear Object_4 notch via manifold3d 3D CSG.
- Catch-face undercut: +12.5 deg (self-holding at mu >= 0.15 and < half of Object_4 torque even at mu=0.12 ->
  spring heads CANNOT slide past on load even at 19 N!).
- Full stock hook height (Y=155.20 -> +1.57..+1.88 mm rest protrusion) with sharp crisp rear-top catch edge (no bevel!).
- Smooth underside & front-lower bumper relief (leaves 3.16 x 5.0 mm = 15.8 mm^2 solid PLA arm) ->
  hook drops -0.87 to -1.66 mm BELOW chamber floor across ALL pin positions (pin_z = 20.6..26.6),
  eliminating the +0.01..+0.74 mm hard-stop hang-up that made the old 10.5 deg trigger fail to fire!
"""
import sys, numpy as np, trimesh, manifold3d
from shapely.geometry import Polygon, LineString
sys.path.insert(0, '/tmp/ChamberTriggerMap')
import stretch

o17 = trimesh.load('/tmp/ssb7/006_Object_17_0.stl')
o2_stock = trimesh.load('/tmp/ssb7/049_Assembly_1.stl')
axis, piv, outer, hole = stretch._arm_axis(o2_stock)

pz_ref = 22.60; th_ref = 296.0
c0, s0 = np.cos(np.radians(th_ref)), np.sin(np.radians(th_ref))
R0 = np.array([[c0, -s0], [s0, c0]])
P0 = np.array([pz_ref, stretch.PIN_Y])

def o17_to_o2(zy_pts):
    return (np.atleast_2d(zy_pts) - P0) @ R0 + piv

def make_extruded_cutter(poly_zy, z0=-1.0, z1=6.0):
    p = Polygon(o17_to_o2(np.array(poly_zy)))
    if not p.is_valid: p = p.buffer(0)
    m = trimesh.creation.extrude_polygon(p, height=z1 - z0)
    m.apply_translation([0, 0, z0])
    return manifold3d.Manifold(manifold3d.Mesh(
        vert_properties=np.asarray(m.vertices, dtype=np.float32),
        tri_verts=np.asarray(m.faces, dtype=np.uint32)
    ))

m_o2 = manifold3d.Manifold(manifold3d.Mesh(
    vert_properties=np.asarray(o2_stock.vertices, dtype=np.float32),
    tri_verts=np.asarray(o2_stock.faces, dtype=np.uint32)
))

# 1. Catch-face undercut to +12.5 deg (pivoting around full-height stock rear-top corner Z=9.78, Y=155.17!)
alpha_deg = 12.5
y_top = 155.18
z_top = 9.78
y_arm_top = 152.70
z_bot_arm = z_top - (y_top - y_arm_top) * np.tan(np.radians(alpha_deg))
cut_undercut = [(z_top, y_top), (z_bot_arm, y_arm_top), (10.5, y_arm_top), (10.5, 156.5), (z_top, 156.5)]

# 2. Smooth underside & front-lower bumper relief (leaves 3.16 mm solid arm depth while dropping hook ~-0.9 mm below floor!)
cut_underside = [
    (3.5, 146.5),
    (14.5, 146.5),
    (14.5, 148.45),
    (12.2, 149.45),
    (7.6, 149.55),
    (5.5, 151.90),
    (3.5, 151.90),
]

res_m = (m_o2 - make_extruded_cutter(cut_undercut)) - make_extruded_cutter(cut_underside)
rm = res_m.to_mesh()
o2_crisp = trimesh.Trimesh(vertices=np.array(rm.vert_properties[:, :3], dtype=np.float64),
                           faces=np.array(rm.tri_verts, dtype=np.int64), process=True)
assert o2_crisp.is_watertight, "Not watertight!"

out_stl = '/home/rob/.gemini/antigravity-cli/brain/16cb4462-544b-4896-b7f7-443113d0f586/scratch/Object_2_crisp_trigger.stl'
o2_crisp.export(out_stl)
print(f"Crisp O2 v2 (12.5 deg): watertight={o2_crisp.is_watertight}, vol={o2_crisp.volume:.1f} mm^3 (stock={o2_stock.volume:.1f})")

rows = stretch._fit(o17, o2_crisp, 0.0)
print("\n=== Crisp O2 v2 (12.5 deg + sub-floor relief) Trigger Sweep ===")
for r in rows:
    if not r['feasible']:
        print(f"  pin_z={r['pin_z']:5.2f} INFEASIBLE")
        continue
    print(f"  pin_z={r['pin_z']:5.2f} rest={r['th_rest']:5.1f}deg prot={r['hook_protrusion_rest']:+5.2f}mm | max={r['th_max']:5.1f}deg top_at_pull={r['hook_top_max_pull']:+5.2f}mm clears={r['clears_at_full_pull']} z_rear={r['hook_rear_face_z']:.2f}")

# Verify actual catch-face angle & hook neck width & arm depth at rest (pin_z=22.6)
sec = o2_crisp.section([0,0,1], [0,0,2.5]).to_planar(to_2D=np.eye(4))[0].polygons_full[0]
r_mid = [r for r in rows if r['feasible']][2] # pin_z=22.6
c1, s1 = np.cos(np.radians(r_mid['th_rest'])), np.sin(np.radians(r_mid['th_rest']))
ext_rest = (np.array(sec.exterior.coords) - piv) @ np.array([[c1, -s1], [s1, c1]]).T + np.array([r_mid['pin_z'], stretch.PIN_Y])
poly_rest = Polygon(ext_rest)
# Measure catch-face Z at Y=153.5 and Y=155.0
z_lo = LineString([(5, 153.5), (12, 153.5)]).intersection(poly_rest).bounds[2]
z_hi = LineString([(5, 155.0), (12, 155.0)]).intersection(poly_rest).bounds[2]
ang_meas = np.degrees(np.arctan2(z_hi - z_lo, 1.5))
neck = LineString([(5, 152.8), (12, 152.8)]).intersection(poly_rest)
arm = LineString([(11.0, 145), (11.0, 158)]).intersection(poly_rest)
print(f"\nMeasured catch face: Z(153.5)={z_lo:.2f} -> Z(155.0)={z_hi:.2f} => angle = {ang_meas:+.1f} deg (+ = undercut)")
print(f"Hook neck width at Y=152.8: {neck.bounds[2]-neck.bounds[0]:.2f} mm | Arm depth at Z=11.0: {arm.bounds[3]-arm.bounds[1]:.2f} mm")
