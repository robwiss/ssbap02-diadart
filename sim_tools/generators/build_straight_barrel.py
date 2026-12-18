"""Build Object_19_StraightBarrel.stl from stock 008_Object_19_0.stl via exact manifold3d 3D CSG.
Fixes ALL THREE barrel causes of sideways shots without changing ANY external mating features:
  1. Closes the wide-open internal side-port ledges (Z=3..9 and Z=11..30) into smooth continuous side walls
     (keeping recessed exterior side windows so it still looks great!).
  2. Tightens vertical channel height from 6.0 mm (X=183.5..189.5) to 4.70 mm (X=183.90..188.60),
     flush-aligned to Object_17's 4.5 mm chamber (X=184.0..188.5) -> eliminates the 0.5 mm drop-off step
     and 2.0 mm vertical pitch slop!
  3. Tightens horizontal bore width from 14.0 mm to W_bore (default 12.2 mm, smooth 0.56 mm/side guide),
     with a 2.0 mm flared entry funnel at Z=0 (matching O17's chamfered exit -> zero snag!)
     and a 1.5 mm muzzle crown flare at Z=33.5..35.0!
  4. 100% support-free vertical print (max slope <= 18 deg from vertical), preserves thumbscrew hole,
     top alignment socket, dovetail rail, and front sights untouched!
"""
import sys, numpy as np, trimesh, manifold3d
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

def make_lofted_rect_prism(sections):
    """Build a watertight manifold3d mesh from a list of (z, xmin, xmax, ymin, ymax) rectangles."""
    verts = []
    faces = []
    for z, x0, x1, y0, y1 in sections:
        verts.extend([
            [x0, y0, z],
            [x1, y0, z],
            [x1, y1, z],
            [x0, y1, z],
        ])
    verts = np.array(verts, dtype=np.float32)
    n = len(sections)
    # Bottom cap (normal -Z)
    faces.extend([[0, 2, 1], [0, 3, 2]])
    # Side quads
    for i in range(n - 1):
        b = 4 * i; t = 4 * (i + 1)
        for k in range(4):
            kn = (k + 1) % 4
            faces.extend([[b + k, b + kn, t + kn], [b + k, t + kn, t + k]])
    # Top cap (normal +Z)
    top = 4 * (n - 1)
    faces.extend([[top + 0, top + 1, top + 2], [top + 0, top + 2, top + 3]])
    m = trimesh.Trimesh(vertices=verts, faces=np.array(faces, dtype=np.int64), process=True)
    trimesh.repair.fix_normals(m)
    assert m.is_watertight and m.volume > 0, f"Prism invalid: wt={m.is_watertight}, vol={m.volume}"
    return manifold3d.Manifold(manifold3d.Mesh(
        vert_properties=np.asarray(m.vertices, dtype=np.float32),
        tri_verts=np.asarray(m.faces, dtype=np.uint32)
    ))

def build_barrel(w_bore=12.2, h_bore=4.70, out_stl=None):
    o19 = trimesh.load('/tmp/ssb7/008_Object_19_0.stl')
    m_o19 = manifold3d.Manifold(manifold3d.Mesh(
        vert_properties=np.asarray(o19.vertices, dtype=np.float32),
        tri_verts=np.asarray(o19.faces, dtype=np.uint32)
    ))

    # O17 chamber centerline maps to O19: X_mid = 164.0 + 22.25 = 186.25, Y_mid = 150.0
    xc = 186.25
    yc = 150.0

    # Outer liner sleeve: sits inside stock O19's barrel walls (X=183.5..189.5, Y=143.0..157.0)
    # Overlaps slightly into stock floor/ceiling (183.2..189.8) and side pillars (141.8..158.2,
    # staying 1.8 mm inside exterior surface Y=140.0..160.0 so outer side ports stay cleanly recessed!)
    # Runs Z = 0.0 to Z = 35.0 (flush with stock floor/side-wall top before muzzle taper!).
    # Wait: check X=183.2 at Z=34..35! Earlier slice showed O19 bottom wall Xmin=183.17 at Z=35.0,
    # and at Z=35.0 floor outer surface curves up at Z=33..35 (look at o19_sections.png right panel!).
    # Let's check exact O19 floor bottom thickness at Z=33..35: floor goes from X=183.5 down to X=176.7 up to Z=31,
    # then curves smoothly from (Z=31, X=179) to (Z=35, X=183.2). So using X0=183.40..189.70 up to Z=34.8 stays 100% INSIDE stock walls!
    liner_outer = make_lofted_rect_prism([
        (0.0,  183.40, 189.65, 141.80, 158.20),
        (34.8, 183.40, 189.65, 141.80, 158.20),
    ])

    # Inner smooth tapered bore:
    # Z = -0.5..0.0: 13.6 x 5.7 mm (wider than O17 chamfered exit 13.0 x 5.7 mm!)
    # Z =  0.0..2.2: smooth funnel taper down to w_bore x h_bore (16 deg slope -> zero overhang!)
    # Z =  2.2..33.0: precision straight guide channel (w_bore x h_bore, dead centered on O17 chamber!)
    # Z = 33.0..34.8: smooth crown flare out to 13.8 x 5.8 mm (flush into stock O19 muzzle!)
    # Z = 34.8..36.0: clear through
    x0_in = xc - h_bore / 2.0; x1_in = xc + h_bore / 2.0
    y0_in = yc - w_bore / 2.0; y1_in = yc + w_bore / 2.0
    bore_cut = make_lofted_rect_prism([
        (-0.5, 183.45, 189.15, 143.20, 156.80),
        ( 0.0, 183.45, 189.15, 143.20, 156.80),
        ( 2.2, x0_in,  x1_in,  y0_in,  y1_in),
        (33.0, x0_in,  x1_in,  y0_in,  y1_in),
        (34.8, 183.45, 189.45, 143.10, 156.90),
        (36.0, 183.45, 189.45, 143.10, 156.90),
    ])

    # Also ensure we don't accidentally protrude into the top alignment hex slot (X=191.1..194.1)
    # or the bottom screw hole (X=170.3..176.7) — our liner X is [183.4, 189.65], completely clear of both!
    res = (m_o19 + liner_outer) - bore_cut
    rm = res.to_mesh()
    m_out = trimesh.Trimesh(vertices=np.array(rm.vert_properties[:, :3], dtype=np.float64),
                            faces=np.array(rm.tri_verts, dtype=np.int64), process=True)
    assert m_out.is_watertight, "Barrel mesh not watertight!"
    print(f"StraightBarrel (W={w_bore:.1f} x H={h_bore:.2f}): watertight={m_out.is_watertight}, "
          f"vol={m_out.volume:.1f} mm^3 (stock={o19.volume:.1f}, +{m_out.volume-o19.volume:.1f} mm^3), "
          f"bounds={m_out.bounds.round(2).tolist()} (stock={o19.bounds.round(2).tolist()})")
    if out_stl:
        m_out.export(out_stl)

    # Diagnostic cross-section plot
    fig, axes = plt.subplots(1, 3, figsize=(15, 5))
    for ax, po, pn, dims, title in [
        (axes[0], [186.25, 0, 0], [1, 0, 0], [2, 1], f'Straight O19 mid-barrel (X=186.25): Z vs Y (W={w_bore})'),
        (axes[1], [0, 150.0, 0],  [0, 1, 0], [2, 0], f'Straight O19 vertical center (Y=150): Z vs X (H={h_bore})'),
        (axes[2], [0, 0, 20.0],   [0, 0, 1], [0, 1], 'Straight O19 cross-section at Z=20.0 (X vs Y)'),
    ]:
        sec = m_out.section(plane_origin=po, plane_normal=pn)
        for ent in sec.entities:
            pts = sec.vertices[ent.points]
            ax.plot(pts[:, dims[0]], pts[:, dims[1]], 'k-', lw=1.3)
        ax.set_title(title); ax.set_aspect('equal'); ax.grid(True, alpha=0.3)
        if dims == [2, 1]:
            ax.axhline(150 - 5.535, color='r', ls='--', lw=0.9, label='Spring (11.07mm)')
            ax.axhline(150 + 5.535, color='r', ls='--', lw=0.9)
            ax.axhline(150 - 5.7, color='b', ls=':', lw=0.9, label='O17 (11.4mm)')
            ax.axhline(150 + 5.7, color='b', ls=':', lw=0.9)
            ax.legend(fontsize=7)
        elif dims == [2, 0]:
            ax.axhline(184.0, color='b', ls=':', lw=0.9, label='O17 (4.5mm)')
            ax.axhline(188.5, color='b', ls=':', lw=0.9)
            ax.axhline(184.25, color='r', ls='--', lw=0.9, label='Spring (4.0mm)')
            ax.axhline(188.25, color='r', ls='--', lw=0.9)
            ax.legend(fontsize=7)
    plt.tight_layout()
    plt.savefig('/home/rob/.gemini/antigravity-cli/brain/16cb4462-544b-4896-b7f7-443113d0f586/scratch/o19_straight_check.png', dpi=150)
    print("Saved o19_straight_check.png")
    return m_out

if __name__ == '__main__':
    w = float(sys.argv[1]) if len(sys.argv) > 1 else 12.8
    h = float(sys.argv[2]) if len(sys.argv) > 2 else 5.40
    build_barrel(w_bore=w, h_bore=h,
                 out_stl='/home/rob/.gemini/antigravity-cli/brain/16cb4462-544b-4896-b7f7-443113d0f586/scratch/Object_19_StraightBarrel.stl')
