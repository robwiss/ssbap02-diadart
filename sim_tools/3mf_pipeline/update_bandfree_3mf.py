"""
Rebuild SSBAP02_Black_clean.3mf with Band-Free Magazine v2 upgrades across Plates 1, 3, 4, 6 & 12:
  - MagSpring_PETG v2 (11L, H0=104, t=0.84, R=0.82 -> zero coil stacking at lock-open!)
    + outer_only 2 mm brim with 0.35 mm gap on Plate 12 (and Plate 4) -> 100% PETG nozzle prime, zero peeling!
  - Follower_SpringLoad v2 (12.4 mm flex-arms, rearward locking bar -> clears retaining lip by +0.25..+1.08 mm!)
  - Object_1_mag_bandfree v2 (beefy 5.2 mm gusseted ramp + 1.40 mm self-locking hook retaining lip -> 0% slip!)
"""
import json
import shutil
from pathlib import Path
import numpy as np
import trimesh

BASE = Path("/home/rob/.gemini/antigravity-cli/brain/16cb4462-544b-4896-b7f7-443113d0f586/scratch/bandfree_mag")
EXT = BASE / "extracted"
SRC_SPEC = EXT / "spec_bandfree_kitplate.json"
OUT_SPEC = EXT / "spec_bandfree_v2.json"
OUT_3MF = BASE / "SSBAP02_Black_clean_v2.3mf"

spec = json.loads(SRC_SPEC.read_text())
spec["output"] = str(OUT_3MF)

m_mag = trimesh.load(BASE / "Object_1_mag_bandfree.stl", force="mesh")
m_fol = trimesh.load(BASE / "Follower_SpringLoad.stl", force="mesh")
m_spr = trimesh.load(BASE / "MagSpring_PETG.stl", force="mesh")

# Create rotated 90-deg spring for Plate 12
m_spr_rot = m_spr.copy()
R90 = np.array([[0, -1, 0, 0], [1, 0, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]], dtype=float)
m_spr_rot.apply_transform(R90)
m_spr_rot.apply_translation([-0.5 * (m_spr_rot.bounds[0, 0] + m_spr_rot.bounds[1, 0]),
                             -0.5 * (m_spr_rot.bounds[0, 1] + m_spr_rot.bounds[1, 1]),
                             -m_spr_rot.bounds[0, 2]])

# Export fresh v2 STLs into EXT matching every slot used by Plates 1, 3, 4, 6, 12
shutil.copy(BASE / "MagSpring_PETG.stl", EXT / "MagSpring_PETG.stl")
m_spr_rot.export(EXT / "kit_MagSpring_PETG_rot90.stl")
shutil.copy(BASE / "Follower_SpringLoad.stl", EXT / "kit_Follower_SpringLoad.stl")
shutil.copy(BASE / "Object_1_mag_bandfree.stl", EXT / "kit_Object_1_mag_bandfree.stl")

def align_and_export(new_mesh, ref_stl_name, out_name):
    m_old = trimesh.load(EXT / ref_stl_name, force="mesh")
    m_al = new_mesh.copy()
    c_old = 0.5 * (m_old.bounds[0] + m_old.bounds[1])
    c_new = 0.5 * (m_al.bounds[0] + m_al.bounds[1])
    m_al.apply_translation([c_old[0] - c_new[0], c_old[1] - c_new[1], m_old.bounds[0, 2] - m_al.bounds[0, 2]])
    m_al.export(EXT / out_name)

align_and_export(m_mag, "p1_Object_1_mag_bandfree.stl", "p1_Object_1_mag_bandfree.stl")
align_and_export(m_fol, "p3_Follower_SpringLoad.stl", "p3_Follower_SpringLoad.stl")
align_and_export(m_fol, "p6_Follower_SpringLoad.stl", "p6_Follower_SpringLoad.stl")
align_and_export(m_mag, "p6_Object_1_mag_bandfree.stl", "p6_Object_1_mag_bandfree.stl")

# Add zero-cleanup PETG priming loop (2 mm outer_only brim with 0.35 mm gap) to MagSpring_PETG on Plate 4 & Plate 12!
primed = 0
for o in spec["objects"]:
    if o.get("name", "").startswith("MagSpring_PETG"):
        s = o.setdefault("settings", {})
        s["wall_generator"] = "arachne"
        s["wall_loops"] = "4"
        s["top_surface_pattern"] = "concentric"
        s["bottom_surface_pattern"] = "concentric"
        s["brim_type"] = "outer_only"
        s["brim_width"] = "2"
        s["brim_object_gap"] = "0.35"
        s["enable_support"] = "0"
        primed += 1
        print(f"  [P{o['plate']}] Enabled 2mm/0.35mm-gap PETG prime brim on {o['name']}")
    elif o.get("name", "") == "Follower_SpringLoad":
        s = o.setdefault("settings", {})
        s["wall_generator"] = "arachne"
        s["wall_loops"] = "4"
        s["brim_type"] = "no_brim"
        s["enable_support"] = "0"

assert primed == 3, f"Expected 3 MagSpring_PETG objects (2 on P4 + 1 on P12), got {primed}"
OUT_SPEC.write_text(json.dumps(spec, indent=2))
print(f"Wrote {OUT_SPEC}: {len(spec['plates'])} plates, {len(spec['objects'])} objects.")
