import json, os, shutil, copy, trimesh, numpy as np

BUILD = "/home/rob/.gemini/antigravity-cli/brain/16cb4462-544b-4896-b7f7-443113d0f586/scratch/clean_final_build"
OUT_3MF = "/mnt/c/Users/rob/Documents/CAD/SSBAP02_Black/SSBAP02_Black_clean.3mf"

with open(f"{BUILD}/spec.json") as f:
    spec = json.load(f)

spec["output"] = OUT_3MF

# Helper: find objects by plate
def objs_on(p):
    return [o for o in spec["objects"] if o["plate"] == p]

# Locate source STLs we need from extracted build dir
upright_mag_stl = None
wide_fol_stl = None
crisp_trig_stl = None
straight_barrel_stl = None
hd_bolt_obj = None

for o in spec["objects"]:
    p = o["plate"]
    stl0 = o["parts"][0]["stl"]
    m = trimesh.load(f"{BUILD}/{stl0}")
    if p == 7 and m.extents[2] > 90.0:
        upright_mag_stl = stl0
    elif p == 7 and abs(m.extents[0] - 35.8) < 0.2:
        wide_fol_stl = stl0
    elif p == 12:
        crisp_trig_stl = stl0
    elif p == 13:
        straight_barrel_stl = stl0
    elif p == 16:
        hd_bolt_obj = copy.deepcopy(o)

assert all([upright_mag_stl, wide_fol_stl, crisp_trig_stl, straight_barrel_stl, hd_bolt_obj]), \
    f"Missing source parts: {upright_mag_stl}, {wide_fol_stl}, {crisp_trig_stl}, {straight_barrel_stl}, {hd_bolt_obj is not None}"

print("Found upgrade STLs:", upright_mag_stl, wide_fol_stl, crisp_trig_stl, straight_barrel_stl)

# Map old plate numbers -> new plate numbers (dropping 3, 8, 9, 10, 11, 12, 13, 16)
plate_map = {
    1: 1,
    2: 2,
    4: 3,
    5: 4,
    6: 5,
    7: 6,
    14: 7,
    15: 8,
}

# Build new plates list preserving plate-level metadata (filament_maps, print_sequence, names, etc.)
new_plates = []
for old_p in [1, 2, 4, 5, 6, 7, 14, 15]:
    pl = copy.deepcopy(spec["plates"][old_p - 1])
    # Give unnamed plates clear helpful names too
    if not pl.get("name"):
        default_names = {
            1: "Main body & upright mag",
            2: "Grip & heavy-duty bolt",
            4: "Trigger, mag catch & accents",
            5: "Trigger return spring (PETG)",
        }
        pl["name"] = default_names.get(old_p, "")
    new_plates.append(pl)

new_objects = []
o15_kept = 0

for o in spec["objects"]:
    old_p = o["plate"]
    if old_p not in plate_map:
        continue  # deletes plates 3, 8, 9, 10, 11, 12, 13, 16

    obj = copy.deepcopy(o)
    obj["plate"] = plate_map[old_p]
    name = obj.get("name", "")
    stl0 = obj["parts"][0]["stl"]
    m0 = trimesh.load(f"{BUILD}/{stl0}")

    # --- Plate 1 modifications ---
    if old_p == 1:
        # Delete Object_8 (stock bolt rod replaced by HeavyDuty_Bolt_PLA)
        if name == "Object_8":
            print("  [Plate 1] Deleting stock Object_8 (bolt rod)")
            continue
        # Replace sideways Object_1 magazine (extents ~97.4 x 16 x 38.6) with Plate 7 upright mag
        if name == "Object_1" and m0.extents[0] > 90.0:
            print("  [Plate 1] Replacing sideways Object_1 mag with Plate 7 upright zero-support mag")
            dst = f"{BUILD}/plate1_Object_1_upright.stl"
            shutil.copy(f"{BUILD}/{upright_mag_stl}", dst)
            obj["parts"][0]["stl"] = "plate1_Object_1_upright.stl"
            obj["parts"][0]["name"] = "Object_1"
            obj.pop("source", None)
            obj["position"] = [215.0, 205.0]
            obj["settings"] = {
                "brim_type": "outer_only",
                "brim_width": "10",
                "enable_support": "0",
            }
        # Replace stock Object_19 barrel with Object_19_StraightBarrel
        elif name == "Object_19":
            print("  [Plate 1] Replacing stock Object_19 with Object_19_StraightBarrel")
            dst = f"{BUILD}/plate1_Object_19_StraightBarrel.stl"
            shutil.copy(f"{BUILD}/{straight_barrel_stl}", dst)
            obj["name"] = "Object_19_StraightBarrel"
            obj["parts"][0]["stl"] = "plate1_Object_19_StraightBarrel.stl"
            obj["parts"][0]["name"] = "Object_19_StraightBarrel"
            obj.pop("source", None)
            obj["settings"] = {"brim_type": "outer_only", "brim_width": "5"}

    # --- Plate 2 modifications ---
    elif old_p == 2:
        # Delete Object_1 charging knob (8.4 x 8.15 x 11.8 mm) replaced by HeavyDuty_Bolt_PLA
        if name == "Object_1" and m0.extents[0] < 12.0 and m0.extents[2] < 15.0:
            print("  [Plate 2] Deleting stock Object_1 (bolt charging knob)")
            continue

    # --- Plate 4 (now Plate 3) modifications ---
    elif old_p == 4:
        if name == "Assembly":
            print("  [Plate 3 (was 4)] Replacing trigger (part 1) with Object_2_crisp_trigger & follower (part 0) with wide-band follower")
            # Align Object_2_crisp_trigger onto part 1's exact bounding box
            m_t_old = trimesh.load(f"{BUILD}/{obj['parts'][1]['stl']}")
            m_t_new = trimesh.load(f"{BUILD}/{crisp_trig_stl}")
            m_t_new.apply_translation(m_t_old.bounds[0] - m_t_new.bounds[0])
            assert m_t_new.is_watertight
            m_t_new.export(f"{BUILD}/plate3_Object_2_crisp_trigger.stl")
            obj["parts"][1]["stl"] = "plate3_Object_2_crisp_trigger.stl"
            obj["parts"][1]["name"] = "Object_2_crisp_trigger"

            # Align wide-band follower onto part 0's exact bounding box
            m_f_old = trimesh.load(f"{BUILD}/{obj['parts'][0]['stl']}")
            m_f_new = trimesh.load(f"{BUILD}/{wide_fol_stl}")
            m_f_new.apply_translation(m_f_old.bounds[0] - m_f_new.bounds[0])
            assert m_f_new.is_watertight
            m_f_new.export(f"{BUILD}/plate3_Object_1_follower_wide.stl")
            obj["parts"][0]["stl"] = "plate3_Object_1_follower_wide.stl"
            obj["parts"][0]["name"] = "Object_1_follower_wide"

            obj.pop("source", None)
            s = obj.setdefault("settings", {})
            s["brim_type"] = "outer_only"
            s["brim_width"] = "5"
            s["wall_loops"] = "4"

    # --- Plate 6 (now Plate 5) Pins modifications ---
    elif old_p == 6:
        # Delete Object_11 (2x7x2 bolt-knob pin replaced by monolithic HeavyDuty_Bolt_PLA)
        if name == "Object_11":
            print("  [Plate 5 (was 6)] Deleting Object_11 (obsolete bolt-knob pin)")
            continue
        # Keep only 1 copy of Object_15 (remove the 3 extra copies Claude added)
        if name == "Object_15":
            o15_kept += 1
            if o15_kept > 1:
                print(f"  [Plate 5 (was 6)] Deleting extra duplicate Object_15 (#{o15_kept})")
                continue

    new_objects.append(obj)

# Add HeavyDuty_Bolt_PLA onto Plate 2 at clean non-overlapping position (255.0, 130.0)
hd_bolt_obj["plate"] = 2
hd_bolt_obj["position"] = [255.0, 130.0]
hd_bolt_obj["filament"] = 1
hd_bolt_obj.pop("source", None)
hd_bolt_obj["settings"] = {
    "wall_loops": "8",
    "sparse_infill_density": "100%",
    "top_surface_pattern": "monotonic",
    "enable_support": "0",
}
print("  [Plate 2] Adding HeavyDuty_Bolt_PLA at (255.0, 130.0)")
new_objects.append(hd_bolt_obj)

spec["plates"] = new_plates
spec["objects"] = new_objects

with open(f"{BUILD}/spec.json", "w") as f:
    json.dump(spec, f, indent=2)

print(f"\nUpdated spec.json: {len(new_plates)} plates, {len(new_objects)} objects.")
for i, pl in enumerate(new_plates, 1):
    po = [o for o in new_objects if o["plate"] == i]
    print(f"  Plate {i}: \"{pl.get('name','')}\" ({len(po)} objs): {[o['name'] for o in po[:6]]}{'...' if len(po)>6 else ''}")
