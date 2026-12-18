python3 - <<'EOF'
import json, os, shutil

DEST = "/mnt/c/Users/rob/Documents/CAD/SSBAP02_Black/sim_tools"
SCRATCH = "/home/rob/.gemini/antigravity-cli/brain/16cb4462-544b-4896-b7f7-443113d0f586/scratch"

for sub in ["solvers", "generators", "3mf_pipeline"]:
    os.makedirs(f"{DEST}/{sub}", exist_ok=True)

# 1. Copy core solvers
solvers = [
    ("/tmp/spring/fe.py", "fe.py"),
    (f"{SCRATCH}/audit_plastic.py", "audit_plastic.py"),
    (f"{SCRATCH}/explore_fast_springs.py", "explore_fast_springs.py"),
    (f"{SCRATCH}/sim_sideways.py", "sim_sideways.py"),
    (f"{SCRATCH}/mc_straight.py", "mc_straight.py"),
    (f"{SCRATCH}/mag_catch_fix/opt_diadart_pla.py", "opt_diadart_pla.py"),
]
for src, dst in solvers:
    shutil.copy2(src, f"{DEST}/solvers/{dst}")

# 2. Copy part generators
generators = [
    (f"{SCRATCH}/mag_catch_fix/build_fix.py", "build_diadart_petg_pc_mag.py"),
    (f"{SCRATCH}/mag_catch_fix/build_diadart_pla.py", "build_diadart_pla.py"),
    (f"{SCRATCH}/build_strong_object4.py", "build_strong_object4.py"),
    (f"{SCRATCH}/opt_object4_corot.py", "opt_object4_corot.py"),
    (f"{SCRATCH}/build_crisp_trigger.py", "build_crisp_trigger.py"),
    (f"{SCRATCH}/build_straight_barrel.py", "build_straight_barrel.py"),
    (f"{SCRATCH}/mag_catch_fix/orig_mag_upright.py", "build_mag_upright_follower.py"),
]
for src, dst in generators:
    shutil.copy2(src, f"{DEST}/generators/{dst}")

# 3. Extract the final HeavyDuty_Bolt_PLA generator from transcript_full.jsonl
p = "/home/rob/.gemini/antigravity-cli/brain/16cb4462-544b-4896-b7f7-443113d0f586/.system_generated/logs/transcript_full.jsonl"
bolt_code = None
with open(p) as f:
    for line in f:
        if "hd_bolt_stroke_verify.png" in line and "manifold3d" in line:
            d = json.loads(line)
            if d.get("type") == "PLANNER_RESPONSE":
                for tc in d.get("tool_calls", []):
                    cmd = tc.get("args", {}).get("CommandLine", "")
                    if "hd_bolt_stroke_verify.png" in cmd and "manifold3d" in cmd:
                        lines = cmd.splitlines()
                        if lines[0].startswith("python3") and lines[-1].strip() == "EOF":
                            cmd = "\n".join(lines[1:-1])
                        bolt_code = cmd
if bolt_code:
    with open(f"{DEST}/generators/build_heavy_duty_bolt.py", "w", encoding="utf-8") as fo:
        fo.write(bolt_code + "\n")
    print(f"Extracted build_heavy_duty_bolt.py ({len(bolt_code)} bytes)")
else:
    print("WARNING: bolt generator not found in transcript")

# 4. Copy 3MF pipeline & chart/doc tools
pipeline = [
    (f"{SCRATCH}/mag_catch_fix/make_clean_3mf.py", "make_clean_3mf.py"),
    (f"{SCRATCH}/mag_catch_fix/make_chart_clean.py", "make_chart_clean.py"),
    (f"{SCRATCH}/mag_catch_fix/write_docs.py", "write_docs.py"),
]
for src, dst in pipeline:
    shutil.copy2(src, f"{DEST}/3mf_pipeline/{dst}")

# 5. Write requirements.txt
with open(f"{DEST}/requirements.txt", "w", encoding="utf-8") as fo:
    fo.write("numpy\nscipy\nshapely\ntrimesh\nmanifold3d\nmatplotlib\n")

print("Copied all scripts cleanly!")
EOF
find /mnt/c/Users/rob/Documents/CAD/SSBAP02_Black/sim_tools -type f | sort
