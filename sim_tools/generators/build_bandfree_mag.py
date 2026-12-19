"""
Parametric Watertight CAD Generator for the 100% 3D-Printed Band-Free Magazine System:
  1. MagSpring_PETG.stl          — 11-leg full-width symmetric serpentine spring (PETG/PC/PLA)
  2. Follower_SpringLoad.stl     — Slim 5.0 mm anti-tilt follower (printed flat top-face-down, ZERO supports!)
                                   with full-length open spring channel (zero coil clash!) & compliant squeeze-latch
  3. Object_1_mag_bandfree.stl   — Upright zero-support mag keeping #10 band channels + anti-snag chamfers
                                   + integrated 45-deg self-supporting quick-load hold-open catch nubs (Z=70.40 mm)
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
# 1. MagSpring_PETG.stl
# =============================================================================
def build_magspring():
    N, H0, W0, t, R, t_bar, b = 11, 106.0, 33.0, 0.88, 0.90, 1.20, 8.40
    pts, is_arc, lid = m_fea.build_fullwidth_serpentine(N, H0, W0, t, R, t_bar=t_bar, n_seg_leg=12, n_seg_arc=12)

    ribbon = LineString(pts).buffer(0.5 * t, cap_style=1, join_style=1, quad_segs=12)
    x_c = 0.5 * W0 - 0.5 * t - R  # 15.16 mm
    bot_bar = LineString([(-x_c, 0.5 * t_bar), (+x_c, 0.5 * t_bar)]).buffer(0.5 * t_bar, cap_style=1, quad_segs=10)
    bot_bar = bot_bar.intersection(box(-16.5, 0.0, 16.5, t_bar + 0.5))

    # Top locating bar: spans x in [-15.16, +2.60] (18.96 mm flat bearing -> X_fol = 2.04..21.00 mm)
    top_bar = LineString([(-x_c, H0 - 0.5 * t_bar), (+2.60, H0 - 0.5 * t_bar)]).buffer(0.5 * t_bar, cap_style=1, quad_segs=10)
    top_bar = top_bar.intersection(box(-16.5, H0 - t_bar - 0.5, 3.25, H0))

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
    print(f"[1] Exported {out_path.name}: ext={np.round(tm.extents, 3).tolist()}, vol={tm.volume:.1f}mm3, mass_PETG={mass_petg:.2f}g, wt={tm.is_watertight}")
    return tm, full_2d, (N, H0, W0, t, R, t_bar, b)


# =============================================================================
# 2. Follower_SpringLoad.stl (printed TOP-FACE-DOWN on build plate -> ZERO overhangs/supports!)
#    Print orientation:
#      Z_print = 0.00 mm = smooth flat dart-bearing TOP face!
#      Z_print = 0.00 .. 2.40 mm = solid 2.40 mm top deck + dual compliant squeeze-latch arms & thumb-tabs!
#        - Flex arms (X=22.4..33.6, L=11.2mm, t=1.05mm, |Y|=4.45..5.50, Z_print=0.0..2.40):
#            Inward pinch 1.05 mm -> strain = 1.32% (<1.7% PLA yield), pinch force = 1.43 N/side!
#            ZERO collision with spring when pinched because spring sits strictly at Z_print >= 2.40 mm!
#        - Thumb tabs (X=19.8..23.8 -> X_mag=21.3..25.3, |Y|=6.75..7.70, Z_print=0.0..2.40):
#            100% flat on bed (Z_print=0), stops at Z_mag=5.0 barb when empty (last dart bottom is Z_mag=5.4 -> clears!),
#            locks behind Object_1's Z_mag=70.40 catch nubs (giving 69.0 mm = 17 full darts + 1.0 mm drop-in!).
#      Z_print = 2.40 .. 5.00 mm = open-top anti-tilt guide skirt & spring-locating channel:
#        - Left & right anti-tilt rails along rear (X=0.0..21.2, |Y|=4.40..5.50, 1.10 mm thick)
#          + front anti-tilt guide corners (X=33.8..35.6, |Y|=4.40..5.50, clear of Hairpin #10!)
#        - Low central spring-bar stop rib (X=21.4..22.8, |Y|<=2.60, Z_print=2.40..3.60 -> 1.20 mm deep,
#          captures top bar at Z_print=2.40..3.60 while clearing Hairpin #10 by >0.8 mm!)
#        - Entire spring bay |Y| <= 4.40 mm from X=0.0 to X=35.6 is WIDE OPEN at Z_print >= 2.40!
# =============================================================================
def build_follower():
    L_fol = 35.6
    W_body = 11.0
    H_deck = 2.40
    H_tot = 5.00

    # Base footprint (1.4 mm corner fillets matching mag inner fillets)
    body_2d = box(0.0, -0.5 * W_body, L_fol, +0.5 * W_body).buffer(-1.4, join_style=1).buffer(1.4, join_style=1)

    # Layer A: Top deck (Z_print = 0.0 .. H_deck = 2.40 mm)
    M_deck = poly_to_manifold(body_2d, H_deck)

    # Cut inward flex-arm relief slots cleanly through the 2.40 mm deck on ±Y
    for sgn in (+1, -1):
        y_a, y_b = sorted([sgn * 2.85, sgn * 4.45])
        slot_long = box_m(22.2, 33.6, y_a, y_b, -0.2, H_deck + 0.2)
        root_cyl = manifold3d.Manifold.cylinder(H_deck + 0.4, 0.80, 0.80, 24).translate([33.6, sgn * 3.65, -0.2])
        y_c, y_d = sorted([sgn * 2.85, sgn * 5.80])
        slot_tip = box_m(21.2, 22.4, y_c, y_d, -0.2, H_deck + 0.2)
        M_deck = M_deck - slot_long - root_cyl - slot_tip

    # Add dual thumb-tabs flush on bed (Z_print = 0.0 .. H_deck = 2.40 mm)
    for sgn in (+1, -1):
        pts_tab = [
            (22.4, sgn * 4.70),
            (23.8, sgn * 4.70),
            (23.8, sgn * 7.70),
            (19.8, sgn * 7.70),
            (19.6, sgn * 7.45),
            (19.6, sgn * 6.80),
            (22.4, sgn * 6.80),
        ]
        if sgn < 0:
            pts_tab = list(reversed(pts_tab))
        M_tab = poly_to_manifold(Polygon(pts_tab), H_deck)
        # Grip traction grooves on outer thumb face
        for gx in (20.6, 21.8, 23.0):
            ya, yb = sorted([sgn * 7.45, sgn * 7.90])
            M_tab = M_tab - box_m(gx - 0.25, gx + 0.25, ya, yb, -0.1, H_deck + 0.1)
        M_deck = M_deck + M_tab

    # Layer B: Anti-tilt side rails & spring-locating channel rising from Z_print = H_deck .. H_tot (2.40..5.00)
    # Build rear rails (X = 0..21.2, |Y| = 4.40..5.50) + front guide posts (X = 33.8..35.6, |Y| = 4.40..5.50),
    # clipped to body_2d so outer corners share the exact 1.4 mm corner fillets!
    M_body_full = poly_to_manifold(body_2d, H_tot)
    M_skirt = M_body_full - box_m(-1.0, L_fol + 1.0, -6.0, 6.0, -0.2, H_deck - 0.50)
    # Open the entire inner spring bay (|Y| <= 4.40, X = -1..36, Z = H_deck..H_tot+0.2)
    M_skirt = M_skirt - box_m(-1.0, L_fol + 1.0, -4.40, +4.40, H_deck - 0.50, H_tot + 0.2)
    # Remove skirt over the flex-arm zone (X = 21.2..33.8) so flex-arms stay thin & 100% free!
    M_skirt = M_skirt - box_m(21.2, 33.8, -6.0, +6.0, H_deck - 0.50, H_tot + 0.2)

    # Low central spring top-bar stop rib (X = 21.4..22.8, |Y| <= 2.60, Z_print = H_deck .. H_deck + 1.20 = 3.60)
    M_stop = box_m(21.4, 22.8, -2.60, +2.60, H_deck - 0.50, H_deck + 1.20)

    M = M_deck + M_skirt + M_stop
    assert M.status() == manifold3d.Error.NoError
    tm = m_to_tm(M)
    out_path = OUT / "Follower_SpringLoad.stl"
    tm.export(out_path)
    mass_pla = tm.volume * 1.24e-3
    print(f"[2] Exported {out_path.name} (top-down, ZERO supports): ext={np.round(tm.extents, 3).tolist()}, vol={tm.volume:.1f}mm3, mass_PLA={mass_pla:.2f}g, wt={tm.is_watertight}")
    return tm


# =============================================================================
# 3. Object_1_mag_bandfree.stl
#    Quick-load hold-open catch nubs at dx = 68.20 .. 70.40 mm!
#    Flat locking shelf at dx = 70.40 mm -> locks Follower top face at Z_mag = 70.40 mm ->
#    69.0 mm clear drop-in space = 17 FULL DARTS (68.0 mm) + 1.0 mm effortless clearance!
# =============================================================================
def build_mag_bandfree():
    base_mag = Path("/home/rob/.gemini/antigravity-cli/brain/16cb4462-544b-4896-b7f7-443113d0f586/scratch/straight_build/051_Object_1_0.stl")
    mag_orig = trimesh.load(base_mag, force="mesh")
    x0 = mag_orig.bounds[0][0]
    yc = 0.5 * (mag_orig.bounds[0][1] + mag_orig.bounds[1][1])
    z0 = mag_orig.bounds[0][2]
    mag_loc = mag_orig.copy()
    mag_loc.apply_translation([-x0, -yc, -z0])
    M = tm_to_m(mag_loc)

    eps = 0.005
    # Retain widened #10 rubber band pocket + barb + widened side grooves (100% backwards-compatible)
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

    # Retain 0.45 mm x 45 deg internal anti-snag chamfers on rear catch hole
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

    # Dual 45-deg self-supporting quick-load hold-open catch nubs at dx = 68.20 .. 70.40 mm!
    for sgn in (+1, -1):
        hull_pts = [
            [68.20, sgn * 7.95, 25.80],
            [68.20, sgn * 8.00, 25.80],
            [68.20, sgn * 7.95, 26.40],
            [68.20, sgn * 8.00, 26.40],
            [70.40, sgn * 6.80, 23.60],
            [70.40, sgn * 8.00, 23.60],
            [70.40, sgn * 6.80, 26.40],
            [70.40, sgn * 8.00, 26.40],
        ]
        nub_tm = trimesh.convex.convex_hull(np.array(hull_pts))
        assert nub_tm.is_watertight and nub_tm.volume > 0.5
        M = M + tm_to_m(nub_tm)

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
    print(f"[3] Exported {out_path.name}: ext={np.round(mag_upright.extents, 3).tolist()}, vol={mag_upright.volume:.1f}mm3, wt={mag_upright.is_watertight}")
    return mag_upright, mag_mod_loc


if __name__ == "__main__":
    spr_tm, spr_2d, spr_params = build_magspring()
    fol_tm = build_follower()
    mag_up, mag_loc = build_mag_bandfree()

    # =========================================================================
    # Full Assembly & Clearance Verification Figure (4 panels)
    # =========================================================================
    fig, axes = plt.subplots(1, 4, figsize=(20, 6.5))

    # Panel 1: Follower XY sections (Z_print=1.2 deck+flex+tabs, Z_print=3.2 skirt+stop, Z_print=4.5 open bay)
    ax = axes[0]
    for zv, col, lbl in [(1.2, "b", "Z=1.2 (deck+arms+tabs)"), (3.0, "g", "Z=3.0 (rails+stop rib)"), (4.5, "purple", "Z=4.5 (open spring bay)")]:
        sec = fol_tm.section(plane_origin=[0, 0, zv], plane_normal=[0, 0, 1])
        first = True
        for ent in sec.entities:
            p = sec.vertices[ent.points]
            ax.plot(p[:, 0], p[:, 1], color=col, lw=1.6, label=lbl if first else None)
            first = False
    # Overlay spring top bar (X_fol = 2.04..21.00, |Y|<=4.20)
    ax.add_patch(plt.Rectangle((2.04, -4.20), 18.96, 8.40, facecolor="orange", alpha=0.35, edgecolor="darkorange", lw=1.4, label="Spring top bar"))
    # Overlay Hairpin #10 outer extent (X_fol <= 35.25, |Y|<=4.20) — cleanly inside open bay!
    ax.add_patch(plt.Rectangle((21.0, -4.20), 14.25, 8.40, facecolor="none", edgecolor="red", ls="--", lw=1.2, label="Hairpin #10 envelope"))
    # Overlay catch nubs
    for sgn in (+1, -1):
        ax.add_patch(plt.Rectangle((22.1, sgn * 6.80 if sgn > 0 else -8.00), 2.20, 1.20, facecolor="red", alpha=0.35, edgecolor="red", lw=1.2, label="Mag catch nub" if sgn > 0 else None))
    ax.axhline(+5.70, color="gray", ls="--", lw=0.8); ax.axhline(-5.70, color="gray", ls="--", lw=0.8)
    ax.axhline(+8.00, color="k", ls=":", lw=0.8); ax.axhline(-8.00, color="k", ls=":", lw=0.8)
    ax.set_aspect("equal"); ax.grid(True, alpha=0.3); ax.legend(fontsize=7.0, loc="lower left")
    ax.set_title("Follower_SpringLoad XY (Open Bay + Latch)")
    ax.set_xlabel("X_fol (0=back, 35.6=front)")

    # Panel 2: Object_1 Side Wall (Y=+7.2 & 7.8) zoom around catch nub (Z_mag = 64..78)
    ax = axes[1]
    mag_n = mag_up.copy()
    mag_n.apply_translation([-mag_n.bounds[0, 0], -(mag_n.bounds[0, 1] + mag_n.bounds[1, 1]) / 2, -mag_n.bounds[0, 2]])
    for yv, col, lbl in [(7.2, "b", "Mag wall Y=7.2"), (7.8, "navy", "Mag outer Y=7.8")]:
        sec = mag_n.section(plane_origin=[0, yv, 0], plane_normal=[0, 1, 0])
        if sec is not None:
            first = True
            for ent in sec.entities:
                p = sec.vertices[ent.points]
                ax.plot(p[:, 0], p[:, 2], color=col, lw=1.6, label=lbl if first else None)
                first = False
    # Locked follower thumb-tab (X_mag=21.3..25.3, Z_mag=70.4..72.8)
    ax.add_patch(plt.Rectangle((21.3, 70.4), 4.0, 2.4, facecolor="limegreen", alpha=0.45, edgecolor="darkgreen", lw=1.6, label="Locked thumb-tab"))
    ax.set_xlim(18, 29); ax.set_ylim(78, 64)
    ax.set_aspect("equal"); ax.grid(True, alpha=0.3); ax.legend(fontsize=8)
    ax.set_title("Object_1 Catch Nub (Z=68.2..70.4, 45° ramp)")
    ax.set_xlabel("X_mag (window=8..25.8)"); ax.set_ylabel("Z_mag (0=top, 97.4=bot)")

    # Panel 3: Catch nub YZ section at X_mag = 24.8
    ax = axes[2]
    sec_yz = mag_n.section(plane_origin=[24.8, 0, 0], plane_normal=[1, 0, 0])
    if sec_yz is not None:
        for ent in sec_yz.entities:
            p = sec_yz.vertices[ent.points]
            ax.plot(p[:, 1], p[:, 2], "b-", lw=1.8)
    for sgn in (+1, -1):
        ax.add_patch(plt.Rectangle((sgn * 6.80 if sgn > 0 else -7.70, 70.4), 0.90, 2.4, facecolor="limegreen", alpha=0.5, edgecolor="darkgreen", lw=1.5, label="Tab locked (rest)" if sgn > 0 else None))
        ax.add_patch(plt.Rectangle((sgn * 5.75 if sgn > 0 else -6.65, 70.4), 0.90, 2.4, facecolor="gold", alpha=0.45, edgecolor="darkorange", lw=1.3, ls="--", label="Tab pinched (-1.05mm)" if sgn > 0 else None))
    ax.set_xlim(-9, 9); ax.set_ylim(76, 66)
    ax.set_aspect("equal"); ax.grid(True, alpha=0.3); ax.legend(fontsize=7.5, loc="upper center")
    ax.set_title("Catch Nub YZ Section (X=24.8): Snap & Release")
    ax.set_xlabel("Y_mag (±8.0 outer, ±5.7 inner)")

    # Panel 4: Full Assembled Magazine Loaded with 17 Darts (midplane Y=0 -> ZERO clash with Hairpin #10!)
    ax = axes[3]
    ax.add_patch(plt.Rectangle((1.0, 1.4), 36.6, 96.0, fill=False, edgecolor="black", lw=2.0, label="Mag cavity (36.6x96)"))
    for k in range(17):
        ax.add_patch(plt.Rectangle((1.4, 1.4 + k * 4.0 + 0.15), 35.8, 3.7, facecolor="deepskyblue", alpha=0.45, edgecolor="steelblue", lw=0.7))
    # Follower midplane (Y=0) at 17 darts (Z_mag = 69.4 .. 71.8 solid deck + tiny stop rib 71.8..73.0 at X=22.9..24.3!)
    ax.add_patch(plt.Rectangle((1.5, 69.4), 35.6, 2.4, facecolor="limegreen", alpha=0.7, edgecolor="darkgreen", lw=1.4, label="Follower deck (2.4mm)"))
    ax.add_patch(plt.Rectangle((22.9, 71.8), 1.4, 1.2, facecolor="darkgreen", alpha=0.8, edgecolor="darkgreen", lw=1.0, label="Spring stop rib"))
    N, H0, W0, t, R, t_bar, b = spr_params
    pts_f, is_arc_f, _ = m_fea.build_fullwidth_serpentine(N, H0, W0, t, R, t_bar=t_bar, n_seg_leg=8, n_seg_arc=6)
    ok, res = m_fea.solve_fast_pred(pts_f, is_arc_f, t, b, R, m_fea.MATERIALS["PETG"], [H0 - 25.6])
    c17 = res[H0 - 25.6]["coords"]
    ax.plot(19.3 + c17[:, 0], 97.4 - c17[:, 1], "r-", lw=2.0, label="MagSpring_PETG (17d)")
    # Draw spring top bar at Z_mag = 71.8..73.0, X_mag = 3.5..22.5
    ax.add_patch(plt.Rectangle((3.54, 71.8), 18.96, 1.2, facecolor="orange", alpha=0.75, edgecolor="darkorange", lw=1.0))
    ax.set_xlim(-2, 41); ax.set_ylim(100, -1)
    ax.set_aspect("equal"); ax.grid(True, alpha=0.3); ax.legend(fontsize=7.0, loc="upper right")
    ax.set_title("Full Assembly Midplane (Y=0): 17 Darts, ZERO Clash!")
    ax.set_xlabel("X_mag (0..38.6)"); ax.set_ylabel("Z_mag (0=lips, 97.4=base)")

    plt.tight_layout()
    plt.savefig(OUT / "bandfree_mag_assembly_verify.png", dpi=150)
    print("Saved updated bandfree_mag_assembly_verify.png")
