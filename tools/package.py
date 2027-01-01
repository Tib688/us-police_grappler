"""Rebuilds the JBeam, checks the files and zips the installable mod into dist/. Run: python tools/package.py
Only game files go in: BeamNG asks modders to keep notes, tools and sources out of the zip."""
import os, subprocess, sys, zipfile
R = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
for step in ("gen_jbeam.py", "static_check.py"):
    subprocess.run([sys.executable, os.path.join(R, "tools", step)], check=True)
os.makedirs(os.path.join(R, "dist"), exist_ok=True)
out = os.path.join(R, "dist", "us_police_tire_net_tib688.zip")
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for top in ("lua", "ui", "vehicles"):
        for d, _, fs in os.walk(os.path.join(R, top)):
            for f in sorted(fs):
                p = os.path.join(d, f); z.write(p, os.path.relpath(p, R).replace(os.sep, "/"))
    print(out, len(z.namelist()), "files", os.path.getsize(out) // 1024, "KB")
