"""
Update SSBAP02_Black_clean.3mf with the 100% 3D-printed band-free magazine system:
  - Plate 1 & Plate 6: Swap upright Object_1 mag with Object_1_mag_bandfree.stl (keeps #10 band channels + chamfers + quick-load hold-open catch nubs)
  - Plate 3 (Assembly part 0) & Plate 6: Swap follower with Follower_SpringLoad.stl (top-down zero-support, open spring bay, compliant squeeze-latch)
  - Plate 4 (renamed 'Trigger & mag springs (PETG)'): Add 2x MagSpring_PETG (main mag + spare clip, PETG slot 3, Arachne, 4 walls, concentric)
  - Drop empty Plate 11 if present (exact 10 plates!).
"""
import copy
import json
import shutil
from pathlib import Path
import trimesh
import numpy as np

BASE = Path("/home/rob/.gemini/antigravity-cli/brain/16cb4462-544b-4896-b7f7-443113d0f586/scratch/bandfree_mag")
EXT = BASE / "extracted"
OUT_3MF_SCRATCH = BASE / "SSBAP02_Black_clean_bandfree.3mf"

spec = json.loads((EXT / "spec.json").read_text())
spec["output"] = str(OUT_3MF_SCRATCH)

# Check if plate 11 is empty and drop it cleanly
used_plates = sorted(set(o["plate"] for o in spec["objects"]))
print("Used plates in current clean 3MF:", used_plates)
if len(spec["plates"]) > max(used_plates):
    print(f"Dropping {len(spec['plates']) - max(used_plates)} empty trailing plate(s)")
    spec["plates"] = spec["plates"][:max(used_plates)]

# Rename Plate 4 cleanly
spec["plates"][3]["name"] = "Trigger & mag springs (PETG)"

# Copy our new watertight STLs into EXT
mag_stl_src = BASE / "Object_1_mag_bandfree.stl"
fol_stl_src = BASE / "Follower_SpringLoad.stl"
spr_stl_src = BASE / "MagSpring_PETG.stl"

m_mag_new = trimesh.load(mag_stl_src, force="mesh")
m_fol_new = trimesh.load(fol_stl_src, force="mesh")
m_spr_new = trimesh.load(spr_stl_src, force="mesh")
assert m_mag_new.volume > 10000 and m_fol_new.volume > 900 and m_spr_new.volume > 3000

# Copy MagSpring_PETG.stl for Plate 4
shutil.copy(spr_stl_src, EXT / "MagSpring_PETG.stl")

swapped_p1_mag = False
swapped_p3_fol = False
swapped_p6_mag = False
swapped_p6_fol = False
p4_o4_fil = 3

for o in spec["objects"]:
    p = o["plate"]
    name = o.get("name", "")
    parts = o.get("parts", [])

    # Plate 1: upright Object_1 mag (ext ~ 38.6 x 16.0 x 97.4)
    if p == 1 and name == "Object_1" and parts:
        m_old = trimesh.load(EXT / parts[0]["stl"], force="mesh")
        if m_old.extents[2] > 90.0:
            m_aligned = m_mag_new.copy()
            # Align XY center and Z=0 to exact old bounds!
            c_old = 0.5 * (m_old.bounds[0] + m_old.bounds[1])
            c_new = 0.5 * (m_aligned.bounds[0] + m_aligned.bounds[1])
            m_aligned.apply_translation([c_old[0] - c_new[0], c_old[1] - c_new[1], m_old.bounds[0, 2] - m_aligned.bounds[0, 2]])
            m_aligned.export(EXT / "p1_Object_1_mag_bandfree.stl")
            parts[0]["stl"] = "p1_Object_1_mag_bandfree.stl"
            parts[0]["name"] = "Object_1_mag_bandfree"
            o["name"] = "Object_1_mag_bandfree"
            o.pop("source", None)
            o["settings"] = {"brim_type": "outer_only", "brim_width": "10", "enable_support": "0"}
            swapped_p1_mag = True
            print("  [P1] Swapped upright Object_1 -> Object_1_mag_bandfree")

    # Plate 3: Assembly part 0 (Object_1_follower_wide)
    elif p == 3 and name == "Assembly" and len(parts) >= 5:
        m_old = trimesh.load(EXT / parts[0]["stl"], force="mesh")
        assert abs(m_old.extents[0] - 35.8) < 0.3, f"Unexpected P3 part 0 extents: {m_old.extents}"
        m_aligned = m_fol_new.copy()
        c_old = 0.5 * (m_old.bounds[0] + m_old.bounds[1])
        c_new = 0.5 * (m_aligned.bounds[0] + m_aligned.bounds[1])
        m_aligned.apply_translation([c_old[0] - c_new[0], c_old[1] - c_new[1], m_old.bounds[0, 2] - m_aligned.bounds[0, 2]])
        m_aligned.export(EXT / "p3_Follower_SpringLoad.stl")
        parts[0]["stl"] = "p3_Follower_SpringLoad.stl"
        parts[0]["name"] = "Follower_SpringLoad"
        o.pop("source", None)
        s = o.setdefault("settings", {})
        s["wall_loops"] = "4"
        s["brim_type"] = "outer_only"
        s["brim_width"] = "5"
        swapped_p3_fol = True
        print("  [P3] Swapped Assembly part 0 -> Follower_SpringLoad")

    # Plate 4: detect PETG filament slot from Object_4
    elif p == 4 and name == "Object_4":
        p4_o4_fil = o.get("filament") or (parts[0].get("filament") if parts else 3) or 3
        print(f"  [P4] Detected PETG filament slot = {p4_o4_fil} from Object_4")

    # Plate 6: spare clip (by object) — swap BOTH follower and upright mag!
    elif p == 6 and name == "Object_1" and parts:
        m_old = trimesh.load(EXT / parts[0]["stl"], force="mesh")
        if m_old.extents[2] > 90.0:
            m_aligned = m_mag_new.copy()
            c_old = 0.5 * (m_old.bounds[0] + m_old.bounds[1])
            c_new = 0.5 * (m_aligned.bounds[0] + m_aligned.bounds[1])
            m_aligned.apply_translation([c_old[0] - c_new[0], c_old[1] - c_new[1], m_old.bounds[0, 2] - m_aligned.bounds[0, 2]])
            m_aligned.export(EXT / "p6_Object_1_mag_bandfree.stl")
            parts[0]["stl"] = "p6_Object_1_mag_bandfree.stl"
            parts[0]["name"] = "Object_1_mag_bandfree"
            o["name"] = "Object_1_mag_bandfree"
            o.pop("source", None)
            o["settings"] = {"brim_type": "outer_only", "brim_width": "10", "enable_support": "0"}
            swapped_p6_mag = True
            print("  [P6] Swapped upright Object_1 -> Object_1_mag_bandfree")
        elif abs(m_old.extents[0] - 35.8) < 0.3:
            m_aligned = m_fol_new.copy()
            c_old = 0.5 * (m_old.bounds[0] + m_old.bounds[1])
            c_new = 0.5 * (m_aligned.bounds[0] + m_aligned.bounds[1])
            m_aligned.apply_translation([c_old[0] - c_new[0], c_old[1] - c_new[1], m_old.bounds[0, 2] - m_aligned.bounds[0, 2]])
            m_aligned.export(EXT / "p6_Follower_SpringLoad.stl")
            parts[0]["stl"] = "p6_Follower_SpringLoad.stl"
            parts[0]["name"] = "Follower_SpringLoad"
            o["name"] = "Follower_SpringLoad"
            o.pop("source", None)
            o["settings"] = {"wall_loops": "4", "brim_type": "outer_only", "brim_width": "5", "enable_support": "0"}
            swapped_p6_fol = True
            print("  [P6] Swapped follower -> Follower_SpringLoad")

assert all([swapped_p1_mag, swapped_p3_fol, swapped_p6_mag, swapped_p6_fol]), \
    f"Missing swap: p1={swapped_p1_mag}, p3={swapped_p3_fol}, p6m={swapped_p6_mag}, p6f={swapped_p6_fol}"

# Add 2x MagSpring_PETG to Plate 4 (main mag + spare clip!)
# Object_4 & Object_14 sit around X=171..191, Y=164..188.
# Place MagSpring_PETG_1 at X=115, Y=175 (ext 33x106 -> X=98.5..131.5, Y=122..228)
# Place MagSpring_PETG_2 at X=240, Y=175 (ext 33x106 -> X=223.5..256.5, Y=122..228)
for idx, (cx, cy) in enumerate([(115.0, 175.0), (240.0, 175.0)], 1):
    spr_obj = {
        "name": f"MagSpring_PETG_{idx}",
        "plate": 4,
        "position": [cx, cy],
        "filament": p4_o4_fil,
        "parts": [
            {
                "name": "MagSpring_PETG",
                "stl": "MagSpring_PETG.stl",
                "filament": p4_o4_fil,
            }
        ],
        "settings": {
            "wall_generator": "arachne",
            "wall_loops": "4",
            "top_surface_pattern": "concentric",
            "bottom_surface_pattern": "concentric",
            "brim_type": "no_brim",
            "enable_support": "0",
        },
    }
    spec["objects"].append(spr_obj)
    print(f"  [P4] Added MagSpring_PETG_{idx} at ({cx}, {cy}), filament={p4_o4_fil}")

out_spec = EXT / "spec_bandfree.json"
out_spec.write_text(json.dumps(spec, indent=2))
print(f"\nWrote {out_spec}: {len(spec['plates'])} plates, {len(spec['objects'])} objects.")
