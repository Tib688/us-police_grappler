"""Rebuilds the JBeam, checks the files and zips the installable mod into dist/. Run: python tools/package.py
Only game files go in: BeamNG asks modders to keep notes, tools and sources out of the zip.
Textures go in as the DDS files the game itself made from the PNGs (art/textures_dds), as BeamNG asks. After a change of a PNG: start the game
once with a test version that holds the PNGs (--dev <zip>), use the unit, copy the new DDS files from temp/ of the user folder and run this with --textures <that temp folder>."""
import glob, hashlib, json, os, shutil, subprocess, sys, zipfile
R = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
for step in ("gen_jbeam.py", "static_check.py"):
    subprocess.run([sys.executable, os.path.join(R, "tools", step)], check=True)
PNG, DDS = (os.path.join(R, *q) for q in (("vehicles", "common", "usgrappler_tib688"), ("art", "textures_dds")))
USED = open(os.path.join(PNG, "main.materials.json")).read()      # a texture that only the Blender project needs stays out
made = {os.path.basename(p)[:-4]: hashlib.sha1(open(p, "rb").read()).hexdigest() for p in sorted(glob.glob(os.path.join(PNG, "*.png"))) if os.path.basename(p) in USED}
if sys.argv[1:2] == ["--textures"]:
    for n in made: shutil.copyfile(os.path.join(sys.argv[2], n + ".dds"), os.path.join(DDS, n + ".dds"))
    json.dump(made, open(os.path.join(DDS, "sources.json"), "w"), indent=1)
OWN = "--with-configs" in sys.argv     # for this PC only: also the configurations of tools/gen_configs.py, which start from other authors' files
DEV = sys.argv[2] if sys.argv[1:2] == ["--dev"] else None
if not DEV and json.load(open(os.path.join(DDS, "sources.json"))) != made: sys.exit("DDS textures do not belong to the present PNGs, see the text at the top of this file")
os.makedirs(os.path.join(R, "dist"), exist_ok=True)


def pack(name, base, tops):
    out = DEV or os.path.join(R, "dist", name)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for top in tops:
            for d, _, fs in os.walk(os.path.join(base, top)):
                for f in sorted(fs):
                    if f.endswith(".png") and d == PNG and f not in USED: continue
                    if top == "vehicles" and not OWN and (f.endswith((".pc", ".jpg")) or f.startswith("info_")): continue   # made from other authors' car mods
                    p = os.path.join(d, f); q = os.path.relpath(p, base).replace(os.sep, "/")
                    if d == PNG and f.endswith(".png") and not DEV: p, q = os.path.join(DDS, f[:-4] + ".dds"), q[:-4] + ".dds"
                    z.write(p, q)
        print(out, len(z.namelist()), "files", os.path.getsize(out) // 1024, "KB")


pack("us_police_tire_net_tib688.zip", R, ("lua", "scripts", "ui", "vehicles"))
