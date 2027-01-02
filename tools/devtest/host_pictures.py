"""Menu pictures (500 x 280) of the ready configurations, taken in the running test copy of the game. Usage: python host_pictures.py MODEL [MODEL ...] | all"""
import os, subprocess, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "..")]
import host_tests as H, ingame_tests as I, grappler_spec as G
ROOT = os.path.join(HERE, "..", ".."); TMP = tempfile.mkdtemp()

for m in [m for m in G.HOSTS if G.HOSTS[m]["config"]] if sys.argv[1:] == ["all"] else sys.argv[1:]:
    pc = f"{G.PREFIX}_{G.HOSTS[m]['config']}"; I.police(m, pc); I.wait(lambda q: q.get("state"), 15); time.sleep(1.5)
    y = H.look()["unit"]["ugpvr"][1]; H.picture(m, TMP, 3.6, y + 3.3, 1.75, .15, y - 2.1, .72, 40, .6)
    out = os.path.join(ROOT, *G.folder(m).split("/"), pc + ".jpg")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", os.path.join(TMP, m + ".jpg"), "-vf", "crop='min(iw,ih*500/280)':'min(ih,iw*280/500)',scale=500:280:flags=lanczos", "-q:v", "3", out], check=True); print(m, os.path.getsize(out))
