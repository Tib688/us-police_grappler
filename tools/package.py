"""Rebuilds the JBeam and zips mod/ into dist/. Run: python tools/package.py"""
import os, subprocess, sys, zipfile
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
subprocess.run([sys.executable, os.path.join(R, "tools", "gen_jbeam.py")], check=True, stdout=subprocess.DEVNULL)
os.makedirs(os.path.join(R, "dist"), exist_ok=True)
out = os.path.join(R, "dist", "us_police_tire_net_tib688.zip")
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for d, _, fs in os.walk(os.path.join(R, "mod")):
        for f in sorted(fs):
            p = os.path.join(d, f); z.write(p, os.path.relpath(p, os.path.join(R, "mod")).replace(os.sep, "/"))
    print(os.path.normpath(out), len(z.namelist()), "files", os.path.getsize(out) // 1024, "KB")
