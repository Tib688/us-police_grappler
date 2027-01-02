"""Writes a ready police configuration with the tire net for every host in grappler_spec.HOSTS. Run: python -I tools/gen_configs.py [folder with the car mods]
Starts from the vehicle's own police configuration, fits the unit and takes off what would be in the way.
They are made on this PC only and stay out of the repository (.gitignore): they start from files of other authors' mods.
Also writes tools/devtest/vehicles/<model>/ugfast.pc, the same with short service times for the tests."""
import glob, json, os, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, ".."); sys.path.insert(0, HERE)
import grappler_spec as G, host_survey as S
mods = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.expanduser("~"), "BeamMP Serv Manager Data", "mods", "Resources", "Client")


def source(model):
    """The newest mod zip with that vehicle folder."""
    for z in sorted(glob.glob(os.path.join(mods, "*.zip")), key=os.path.getmtime, reverse=True):
        if os.path.getsize(z) > 1e6 and "us_police_tire_net" not in z and any(n.startswith(f"vehicles/{model}/") and n.endswith(".jbeam") for n in zipfile.ZipFile(z).namelist()): return z


for m, H in G.HOSTS.items():
    path = source(m)
    if not path: print(m, "not installed, skipped"); continue
    lib = S.Library(m, path); pc = lib.config(H["config"]); part = f"{G.PREFIX}_{m}"
    nodes, _, _ = lib.build(pc); missing = [n for r in H["rail"] for n in (r.replace("?", "r"), r.replace("?", "l")) if n not in nodes]
    if missing: sys.exit(f"{m}: no such chassis nodes {missing}")
    parts = pc["parts"]; parts.update({s: "" for s in H["off"]}); parts[H["slot"]] = part; pc["model"] = m; pc["parts"] = dict(sorted(parts.items()))
    info = next((S.parse(lib.zip.read(n).decode("utf8", "replace")) for n in lib.zip.namelist() if n.lower() == f"vehicles/{m}/info_{H['config']}.json".lower()), {})
    new = {"Configuration": H["title"], "Config Type": "Police", "Description": H["text"] + " with a front-mounted tire net for ending pursuits."}
    new.update({k: info[k] for k in ("Drivetrain", "Transmission") if isinstance(info.get(k), str)}); new.update(Value=int(info.get("Value") or 30000) + 5270, Population=10)
    d = os.path.join(ROOT, G.folder(m)); name = f"{G.PREFIX}_{H['config']}"
    json.dump(pc, open(os.path.join(d, name + ".pc"), "w", newline="\n"), indent=2); json.dump(new, open(os.path.join(d, f"info_{name}.json"), "w", newline="\n"), indent=2)
    pc["vars"] = {**(pc.get("vars") or {}), "$usgrappler_reload": 6, "$usgrappler_recover": 3}; t = os.path.join(HERE, "devtest", "vehicles", m); os.makedirs(t, exist_ok=True)
    json.dump(pc, open(os.path.join(t, "ugfast.pc"), "w", newline="\n"), indent=2)
    print(f"{m:13}{name:46}{len(parts)} parts  {new['Configuration']}, {new.get('Transmission')}, {new['Value']}")
