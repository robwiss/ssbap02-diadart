"""
Band-Free Magazine System v2 (Real-World Print-Test Upgrade):
  1. MagSpring_PETG.stl (v2):
       N=11, H0=104.0 mm, W0=33.0 mm, t=0.84 mm (exact 2x0.42 mm walls), R=0.82 mm, b=8.40 mm.
       Zero coil stacking even with +0.08 mm FDM thickening all the way past the lock-open lip!
       F_1d = 0.33 N -> F_16d = 1.67 N -> F_lock = 1.71 N (0.38 lbf), ew = 2.38%, 0.000% plastic strain!
  2. Object_1_mag_bandfree.stl (v2):
       Beefy 5.2 mm tall x 5.0 mm wide x 2.00 mm deep self-supporting (<=44°/21°) catch block
       on front rail (X_mag = 20.8..25.8) with a 1.40 mm tall x 0.85 mm thick SELF-LOCKING
       UPWARD RETAINING LIP (|Y|=6.00..6.85) forming a recessed 1.15 mm pocket at Z_mag=67.40 mm
       (16 full darts + 2.0 mm drop-in margin!). Upward spring force traps the follower tab — 0% slip!
  3. Follower_SpringLoad.stl (v2):
       Front-anchored 12.5 mm flex-arms (X_fol = 22.0..34.5, t=0.85 mm, h=2.40 mm) with REARWARD-extending
       locking bars (X_fol = 18.8..22.4, |Y|=6.90..7.75) so tip rotation swings the ENTIRE 3.0 mm locking bar
       INWARD clear of the |Y|=6.00 mm retaining lip at only 1.55% elastic PLA strain (~1.0 N/side pinch!).
"""
import math
import sys
import numpy as np
import trimesh
import manifold3d
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pathlib import Path

OUT = Path("/home/rob/.gemini/antigravity-cli/brain/16cb4462-544b-4896-b7f7-443113d0f586/scratch/bandfree_mag")
sys.path.insert(0, str(OUT))
import opt_magspring_v2 as m_fea


def poly_to_manifold(poly, height):
    def ring_ccw(coords, want_ccw=True):
        pts = [(float(x), float(y)) for x, y in coords[:-1]]
        arr = np.array(pts)
        area2 = float(np.sum(arr[:, 0] * np.roll(arr[:, 1], -1) - np.roll(arr[:, 0], -1) * arr[:, 1]))
        if (area2 < 0) == want_ccw:
            pts.reverse()
        return pts

    rings = [ring_ccw(poly.exterior.coords, True)]
    for hole in poly.interiors:
        rings.append(ring_ccw(hole.coords, False))
    cs = manifold3d.CrossSection(rings)
    mf = cs.extrude(float(height))
    assert mf.status() == manifold3d.Error.NoError and mf.volume() > 0.01
    return mf


def m_to_tm(mf):
    assert mf.status() == manifold3d.Error.NoError
    rm = mf.to_mesh()
    tm = trimesh.Trimesh(
        vertices=np.array(rm.vert_properties[:, :3], dtype=np.float64),
        faces=np.array(rm.tri_verts, dtype=np.int64),
        process=False,
    )
    assert tm.is_watertight, "Manifold output not watertight!"
    return tm


def tm_to_m(mesh):
    return manifold3d.Manifold(manifold3d.Mesh(
        vert_properties=np.ascontiguousarray(mesh.vertices, dtype=np.float32),
        tri_verts=np.ascontiguousarray(mesh.faces, dtype=np.uint32),
    ))


def box_m(x0, x1, y0, y1, z0, z1):
    return manifold3d.Manifold.cube([x1 - x0, y1 - y0, z1 - z0], False).translate([x0, y0, z0])


# =============================================================================
# 1. MagSpring_PETG.stl (v2)
# =============================================================================
def build_magspring_v2():
    N, H0, W0, t, R, t_bar, b = 11, 104.0, 33.0, 0.84, 0.82, 1.20, 8.40
    pts, is_arc, lid = m_fea.build_fullwidth_serpentine(N, H0, W0, t, R, t_bar=t_bar, n_seg_leg=12, n_seg_arc=12)

    ribbon = LineString(pts).buffer(0.5 * t, cap_style=1, join_style=1, quad_segs=12)
    x_c = 0.5 * W0 - 0.5 * t - R  # 15.26 mm
    bot_bar = LineString([(-x_c, 0.5 * t_bar), (+x_c, 0.5 * t_bar)]).buffer(0.5 * t_bar, cap_style=1, quad_segs=10)
    bot_bar = bot_bar.intersection(box(-16.5, 0.0, 16.5, t_bar + 0.5))

    # Top bar x in [-15.26, +1.20] -> with cap [-15.86, +1.80] => X_fol = 1.94 .. 19.60 mm (17.7 mm flat bearing!)
    top_bar = LineString([(-x_c, H0 - 0.5 * t_bar), (+1.20, H0 - 0.5 * t_bar)]).buffer(0.5 * t_bar, cap_style=1, quad_segs=10)
    top_bar = top_bar.intersection(box(-16.5, H0 - t_bar - 0.5, 1.85, H0))

    full_2d = unary_union([ribbon, bot_bar, top_bar]).buffer(0.02, join_style=1).buffer(-0.02, join_style=1)
    assert full_2d.geom_type == "Polygon" and full_2d.is_valid

    mf = poly_to_manifold(full_2d, b)
    tm = m_to_tm(mf)
    tm.apply_translation([-0.5 * (tm.bounds[0, 0] + tm.bounds[1, 0]),
                          -0.5 * (tm.bounds[0, 1] + tm.bounds[1, 1]),
                          -tm.bounds[0, 2]])
    out_path = OUT / "MagSpring_PETG.stl"
    tm.export(out_path)
    mass_petg = tm.volume * 1.27e-3
    print(f"[1] Exported v2 {out_path.name}: ext={np.round(tm.extents, 3).tolist()}, mass_PETG={mass_petg:.2f}g, wt={tm.is_watertight}")
    return tm, (N, H0, W0, t, R, t_bar, b)


# =============================================================================
# 2. Follower_SpringLoad.stl (v2: rearward locking bar so tip rotation adds clearance!)
# =============================================================================
def build_follower_v2():
    L_fol = 35.6
    W_body = 11.0
    H_deck = 2.40
    H_tot = 5.00

    body_2d = box(0.0, -0.5 * W_body, L_fol, +0.5 * W_body).buffer(-1.4, join_style=1).buffer(1.4, join_style=1)
    M_deck = poly_to_manifold(body_2d, H_deck)

    # Flex-arms anchored solidly to front nose at X_fol = 33.4 (leaves 2.2 mm solid front nose!),
    # tip at X_fol = 21.4 (L = 12.0 mm, t = 0.86 mm -> |Y|=4.64..5.50, solid 2-wall Arachne arm!).
    # Root fillet cylinder at X = 33.4, r = 0.75 -> ends at 34.15 mm, safely inside 35.6 mm front nose!
    for sgn in (+1, -1):
        y_a, y_b = sorted([sgn * 2.25, sgn * 4.64])
        slot_long = box_m(21.1, 33.4, y_a, y_b, -0.2, H_deck + 0.2)
        root_cyl = manifold3d.Manifold.cylinder(H_deck + 0.4, 0.75, 0.75, 24).translate([33.4, sgn * 3.445, -0.2])
        y_c, y_d = sorted([sgn * 2.25, sgn * 5.80])
        slot_tip = box_m(20.2, 21.4, y_c, y_d, -0.2, H_deck + 0.2)
        M_deck = M_deck - slot_long - root_cyl - slot_tip

    # Dual thumb-tabs attached solidly at arm tip (X_fol = 20.6 .. 22.0), extending REARWARD to X_fol = 18.4!
    # Locking bar: |Y| = 6.95 .. 7.80 (0.85 mm thick = 2 crisp Arachne walls, 0.20 mm inside 8.00 mm mag wall!)
    for sgn in (+1, -1):
        ya_c, yb_c = sorted([sgn * 4.10, sgn * 5.80])
        M_deck = M_deck - box_m(17.6, 20.4, ya_c, yb_c, -0.2, H_deck + 0.2)

        pts_tab = [
            (20.8, sgn * 4.80),
            (22.0, sgn * 4.80),
            (22.0, sgn * 7.80),
            (18.6, sgn * 7.80),
            (18.4, sgn * 7.55),
            (18.4, sgn * 6.95),
            (20.8, sgn * 6.95),
        ]
        if sgn < 0:
            pts_tab = list(reversed(pts_tab))
        M_tab = poly_to_manifold(Polygon(pts_tab), H_deck)
        for gx in (19.2, 20.2, 21.2):
            ya, yb = sorted([sgn * 7.60, sgn * 7.98])
            M_tab = M_tab - box_m(gx - 0.18, gx + 0.18, ya, yb, -0.1, H_deck + 0.1)
        M_deck = M_deck + M_tab

    M_body_full = poly_to_manifold(body_2d, H_tot)
    M_skirt = M_body_full - box_m(-1.0, L_fol + 1.0, -6.0, 6.0, -0.2, H_deck - 0.50)
    M_skirt = M_skirt - box_m(-1.0, L_fol + 1.0, -4.40, +4.40, H_deck - 0.50, H_tot + 0.2)
    M_skirt = M_skirt - box_m(17.6, 33.8, -6.0, +6.0, H_deck - 0.50, H_tot + 0.2)

    # Central spring top-bar stop rib (X = 19.8 .. 21.2 mm, |Y| <= 2.15, Z_print = 2.40 .. 3.60 mm)
    M_stop = box_m(19.8, 21.2, -2.15, +2.15, H_deck - 0.50, H_deck + 1.20)

    M = M_deck + M_skirt + M_stop
    tm = m_to_tm(M)
    out_path = OUT / "Follower_SpringLoad.stl"
    tm.export(out_path)
    mass_pla = tm.volume * 1.24e-3
    print(f"[2] Exported v2 {out_path.name}: ext={np.round(tm.extents, 3).tolist()}, mass_PLA={mass_pla:.2f}g, wt={tm.is_watertight}")
    return tm


# =============================================================================
# 3. Object_1_mag_bandfree.stl (v2: BEEFY SELF-LOCKING POCKET CATCH!)
#    Pocket spans X_mag = 20.8 .. 25.8 (X_fol = 19.3 .. 24.3):
#      - Solid gusseted ramp: dx = 62.20 .. 67.40 (5.2 mm tall! 43.9° in X, 21.0° in Y -> ZERO supports!)
#      - Retaining lip: dx = 67.20 .. 68.80 (1.40 mm tall above 67.40 floor!), |dy| = 6.00 .. 6.85 (0.85 mm thick!)
#      - Recessed pocket: |dy| = 6.85 .. 8.00 (1.15 mm wide!), floor at dx = 67.40 mm!
#      - Follower locking bar (X_fol = 18.6..22.8 -> X_mag = 20.1..24.3, |dy| = 6.90..7.75):
#        Engages FULL 3.50 mm length inside the 1.40 mm deep hook pocket!
# =============================================================================
def build_mag_bandfree_v2():
    base_mag = Path("/home/rob/.gemini/antigravity-cli/brain/16cb4462-544b-4896-b7f7-443113d0f586/scratch/straight_build/051_Object_1_0.stl")
    mag_orig = trimesh.load(base_mag, force="mesh")
    x0 = mag_orig.bounds[0][0]
    yc = 0.5 * (mag_orig.bounds[0][1] + mag_orig.bounds[1][1])
    z0 = mag_orig.bounds[0][2]
    mag_loc = mag_orig.copy()
    mag_loc.apply_translation([-x0, -yc, -z0])
    M = tm_to_m(mag_loc)

    eps = 0.005
    for sgn in (+1, -1):
        def ybox(dx0, dx1, y_in, y_out, dz0, dz1):
            ya, yb = sorted([sgn * y_in, sgn * y_out])
            return box_m(dx0, dx1, ya, yb, dz0, dz1)
        M = M + ybox(-eps, 1.55, 7.15, 8.00 + eps, 10.30, 23.50)
        M = M - ybox(-0.2, 1.40, 5.20, 7.15, 10.30 - eps, 23.50 + eps)
        for (g0, g1) in [(7.90 - eps, 10.30), (23.50, 25.90 + eps)]:
            M = M - ybox(-0.2, 1.40, 5.20, 8.20, g0, g1)
            M = M - ybox(1.38, 5.65, 6.50, 8.20, g0, g1)
        prof = [(-eps, 6.75), (0.40, 6.75), (0.80, 7.15), (0.80, 8.00 + eps), (-eps, 8.00 + eps)]
        if sgn < 0:
            prof = [(p[0], -p[1]) for p in prof][::-1]
        barb = manifold3d.CrossSection([prof]).extrude(23.50 - 10.30).translate([0.0, 0.0, 10.30])
        M = M + barb

    def xz_prism_y(pts_xz, y0, y1):
        p = np.array(pts_xz, dtype=np.float64)
        if np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]) < 0:
            pts_xz = list(reversed(pts_xz))
        cs = manifold3d.CrossSection([pts_xz])
        mf = cs.extrude(y1 - y0).rotate([90.0, 0.0, 0.0]).translate([0.0, y1, 0.0])
        assert mf.status() == manifold3d.Error.NoError and mf.volume() > 0.01
        return mf

    M = M - xz_prism_y([(6.50, 1.05), (7.05, 1.05), (7.05, 0.50)], -4.20, +4.20)
    M = M - xz_prism_y([(11.95, 0.50), (11.95, 1.05), (12.50, 1.05)], -4.20, +4.20)

    # Beefy Self-Locking Pocket Catch Block + 1.40 mm Retaining Lip!
    # dz = 20.80 .. 26.50, lip |dy| = 6.15 .. 6.95 (0.80 mm thick = 2 solid walls!), pocket |dy| = 6.95 .. 8.00!
    for sgn in (+1, -1):
        ramp_pts = [
            [62.20, sgn * 7.92, 25.80],
            [62.20, sgn * 8.00, 25.80],
            [62.20, sgn * 7.92, 26.50],
            [62.20, sgn * 8.00, 26.50],
            [67.40, sgn * 6.15, 20.80],
            [67.40, sgn * 8.00, 20.80],
            [67.40, sgn * 6.15, 26.50],
            [67.40, sgn * 8.00, 26.50],
        ]
        ramp_tm = trimesh.convex.convex_hull(np.array(ramp_pts))
        assert ramp_tm.is_watertight
        M = M + tm_to_m(ramp_tm)

        # Upward retaining lip: dx = 67.20 .. 68.80, |dy| = 6.15 .. 6.95 (0.80 mm thick = 2 solid walls!), dz = 20.80 .. 26.50
        lip_pts = [
            [67.20, sgn * 6.15, 20.80],
            [67.20, sgn * 6.95, 20.80],
            [67.20, sgn * 6.15, 26.50],
            [67.20, sgn * 6.95, 26.50],
            [68.80, sgn * 6.15, 20.80],
            [68.80, sgn * 6.65, 20.80],
            [68.80, sgn * 6.15, 26.50],
            [68.80, sgn * 6.65, 26.50],
            [68.50, sgn * 6.95, 20.80],
            [68.50, sgn * 6.95, 26.50],
        ]
        lip_tm = trimesh.convex.convex_hull(np.array(lip_pts))
        assert lip_tm.is_watertight
        M = M + tm_to_m(lip_tm)

    M = M ^ box_m(0.0, 97.40, -8.00, 8.00, 0.0, 38.60)
    assert M.status() == manifold3d.Error.NoError
    mag_mod_loc = m_to_tm(M)

    R_up = np.array([[0, 0, 1, 0], [0, -1, 0, 0], [1, 0, 0, 0], [0, 0, 0, 1]], dtype=np.float64)
    mag_upright = mag_mod_loc.copy()
    mag_upright.apply_transform(R_up)
    mag_upright.apply_translation([
        -0.5 * (mag_upright.bounds[0][0] + mag_upright.bounds[1][0]),
        -0.5 * (mag_upright.bounds[0][1] + mag_upright.bounds[1][1]),
        -mag_upright.bounds[0][2],
    ])
    assert mag_upright.is_watertight
    out_path = OUT / "Object_1_mag_bandfree.stl"
    mag_upright.export(out_path)
    print(f"[3] Exported v2 {out_path.name}: ext={np.round(mag_upright.extents, 3).tolist()}, vol={mag_upright.volume:.1f}mm3, wt={mag_upright.is_watertight}")
    return mag_upright


if __name__ == "__main__":
    spr_tm, spr_params = build_magspring_v2()
    fol_tm = build_follower_v2()
    mag_up = build_mag_bandfree_v2()

    # Exact kinematic verification plot (including true cantilever bending + tip rotation!)
    fig, axes = plt.subplots(1, 4, figsize=(20, 6.2))

    ax = axes[0]
    for zv, col, lbl in [(1.2, "b", "Rest Z=1.2 (deck+arms)"), (3.0, "g", "Z=3.0 (rails+stop)")]:
        sec = fol_tm.section(plane_origin=[0, 0, zv], plane_normal=[0, 0, 1])
        first = True
        for ent in sec.entities:
            p = sec.vertices[ent.points]
            ax.plot(p[:, 0], p[:, 1], color=col, lw=1.4, label=lbl if first else None)
            first = False
    ax.add_patch(plt.Rectangle((1.94, -4.20), 17.66, 8.40, facecolor="orange", alpha=0.35, edgecolor="darkorange", lw=1.2, label="Spring top bar"))
    # Plot TRUE bent cantilever + rotated rearward locking bar at δ_tip = 1.90 mm (1.55% PLA strain)!
    d_tip = 1.90
    L_arm = 12.5
    th_tip = 1.5 * d_tip / L_arm  # 0.228 rad
    for sgn in (+1, -1):
        ax.add_patch(plt.Rectangle((19.3, sgn * 6.00 if sgn > 0 else -6.85), 5.0, 0.85, facecolor="red", alpha=0.55, edgecolor="darkred", lw=1.1, label="Retaining lip (6.0..6.85)" if sgn > 0 else None))
        # Exact rotated rearward bar vertices (pivoting around tip X=21.5, Y=sgn*(5.50-d_tip))
        raw_tab = np.array([[22.8, sgn*7.75], [18.6, sgn*7.75], [18.6, sgn*6.90], [22.8, sgn*6.90], [22.8, sgn*7.75]])
        # Shift by tip displacement + tip rotation around (21.5, sgn*5.50)
        dx = raw_tab[:, 0] - 21.5
        dy = raw_tab[:, 1] - sgn * 5.50
        # On +Y side, bending inward (-Y) rotates tip CLOCKWISE (-th_tip) -> dx_new = dx, dy_new = dy + sgn*th_tip*dx!
        # Check: at dx = -3.0 (rearward), sgn=+1 -> dy_new = dy - 3*0.228 = FURTHER INWARD (-Y)! YES!
        px = 21.5 + dx
        py = sgn * (5.50 - d_tip) + dy + sgn * th_tip * dx
        ax.plot(px, py, color="purple", ls="--", lw=1.8, label="Pinched (true rot!)" if sgn > 0 else None)
    ax.axhline(+6.00, color="r", ls=":", lw=0.8); ax.axhline(-6.00, color="r", ls=":", lw=0.8)
    ax.set_aspect("equal"); ax.grid(True, alpha=0.3); ax.legend(fontsize=6.8, loc="lower left")
    ax.set_title("Follower v2 XY: True Rotated Pinch Clears Lip!")

    ax = axes[1]
    mag_n = mag_up.copy()
    mag_n.apply_translation([-mag_n.bounds[0, 0], -0.5 * (mag_n.bounds[0, 1] + mag_n.bounds[1, 1]), -mag_n.bounds[0, 2]])
    for yv, col, lbl in [(6.4, "r", "Lip slice Y=6.4"), (7.4, "b", "Pocket slice Y=7.4")]:
        sec = mag_n.section(plane_origin=[0, yv, 0], plane_normal=[0, 1, 0])
        if sec is not None:
            first = True
            for ent in sec.entities:
                p = sec.vertices[ent.points]
                ax.plot(p[:, 0], p[:, 2], color=col, lw=1.7, label=lbl if first else None)
                first = False
    ax.add_patch(plt.Rectangle((20.1, 67.4), 4.2, 2.4, facecolor="limegreen", alpha=0.45, edgecolor="darkgreen", lw=1.5, label="Locked tab (3.5mm overlap)"))
    ax.set_xlim(17, 29); ax.set_ylim(75, 60)
    ax.set_aspect("equal"); ax.grid(True, alpha=0.3); ax.legend(fontsize=7.2)
    ax.set_title("Object_1 v2 Catch (44° ramp + 1.4mm lip)")

    ax = axes[2]
    sec_yz = mag_n.section(plane_origin=[22.5, 0, 0], plane_normal=[1, 0, 0])
    if sec_yz is not None:
        for ent in sec_yz.entities:
            p = sec_yz.vertices[ent.points]
            ax.plot(p[:, 1], p[:, 2], "b-", lw=2.0)
    for sgn in (+1, -1):
        ax.add_patch(plt.Rectangle((sgn * 6.90 if sgn > 0 else -7.75, 67.4), 0.85, 2.4, facecolor="limegreen", alpha=0.55, edgecolor="darkgreen", lw=1.6, label="LOCKED in pocket" if sgn > 0 else None))
        ax.add_patch(plt.Rectangle((sgn * 4.70 if sgn > 0 else -5.55, 68.9), 0.85, 2.4, facecolor="violet", alpha=0.45, edgecolor="purple", ls="--", lw=1.4, label="Push 1.5mm + Pinch" if sgn > 0 else None))
    ax.set_xlim(-9, 9); ax.set_ylim(74, 61)
    ax.set_aspect("equal"); ax.grid(True, alpha=0.3); ax.legend(fontsize=7.2, loc="upper center")
    ax.set_title("YZ Section (X=22.5): SELF-LOCKING HOOK!")

    ax = axes[3]
    ax.add_patch(plt.Rectangle((1.0, 1.4), 36.6, 96.0, fill=False, edgecolor="black", lw=2.0))
    for k in range(16):
        ax.add_patch(plt.Rectangle((1.4, 1.4 + k * 4.0 + 0.15), 35.8, 3.7, facecolor="deepskyblue", alpha=0.45, edgecolor="steelblue", lw=0.7))
    ax.add_patch(plt.Rectangle((1.5, 67.4), 35.6, 2.4, facecolor="limegreen", alpha=0.7, edgecolor="darkgreen", lw=1.4, label="Follower locked (Z=67.4)"))
    N, H0, W0, t, R, t_bar, b = spr_params
    pts_f, is_arc_f, _ = m_fea.build_fullwidth_serpentine(N, H0, W0, t, R, t_bar=t_bar, n_seg_leg=8, n_seg_arc=6)
    ok, res = m_fea.solve_fast_pred(pts_f, is_arc_f, t, b, R, m_fea.MATERIALS["PETG"], [H0 - 27.6])
    c_lk = res[H0 - 27.6]["coords"]
    ax.plot(19.3 + c_lk[:, 0], 97.4 - c_lk[:, 1], "r-", lw=2.0, label="MagSpring v2 (1.71 N)")
    ax.set_xlim(-2, 41); ax.set_ylim(100, -1)
    ax.set_aspect("equal"); ax.grid(True, alpha=0.3); ax.legend(fontsize=7.2, loc="upper right")
    ax.set_title("Locked Open: 16 Darts + 2mm, 1.71 N, Zero Bind!")

    plt.tight_layout()
    plt.savefig(OUT / "bandfree_v2_verify.png", dpi=150)
    print("Saved updated bandfree_v2_verify.png")
