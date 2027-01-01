"""Lists the nodes of a vehicle configuration without starting the game, to fit the unit to a new host.
Run: python -I tools/host_survey.py <model> <config or ?> [vehicle zip]      reads only, writes nothing.
Simple JBeam reader: parts, slots, nodeOffset/nodeMove and plain "$variables"; expressions ("$=...") count as 0 and are reported."""
import json, os, re, sys, zipfile
GAME = "C:/Program Files (x86)/Steam/steamapps/common/BeamNG.drive/content/vehicles/"
TOKEN = re.compile(r'//[^\n]*|/\*.*?\*/|"((?:[^"\\]|\\.)*)"|([{}\[\]])|([^\s,:{}\[\]"]+)', re.S)


def parse(text):
    """The game's relaxed JSON: comments allowed, commas and colons optional."""
    toks = [("s", m[1]) if m[1] is not None else ("p", m[2]) if m[2] else ("v", m[3]) for m in TOKEN.finditer(text) if m[1] is not None or m[2] or m[3]]
    i = 0

    def value():
        nonlocal i
        kind, t = toks[i]; i += 1
        if kind == "s": return t
        if kind == "v":
            if t in ("true", "false"): return t == "true"
            try: return float(t)
            except ValueError: return t
        end = "}" if t == "{" else "]"; out = {} if t == "{" else []
        while i < len(toks) and toks[i] != ("p", end):
            if end == "}": k = str(value()); out[k] = value()
            else: out.append(value())
        i += 1
        return out
    return value()


class Library:
    def __init__(self, model, path=None):
        self.model, self.parts, self.zip = model, {}, zipfile.ZipFile(path or GAME + model + ".zip")
        for z, folder in ((zipfile.ZipFile(GAME + "common.zip"), "vehicles/common/"), (self.zip, "vehicles/")):
            for n in z.namelist():
                if n.startswith(folder) and n.endswith(".jbeam"):
                    try: d = parse(z.read(n).decode("utf8", "replace"))
                    except Exception as e: print("unreadable", n, repr(e)[:60], file=sys.stderr); continue
                    self.parts.update({k: v for k, v in d.items() if isinstance(v, dict)} if isinstance(d, dict) else {})

    def configs(self): return sorted(n.split("/")[-1][:-3] for n in self.zip.namelist() if n.lower().startswith(f"vehicles/{self.model.lower()}/") and n.endswith(".pc"))

    def config(self, name): return parse(next(self.zip.read(n).decode("utf8", "replace") for n in self.zip.namelist() if n.lower() == f"vehicles/{self.model}/{name}.pc".lower()))

    def slots(self, part):
        for key in ("slots", "slots2"):
            rows = part.get(key) or []
            for r in rows[1:]:
                if isinstance(r, dict) or not r: continue
                opt = next((x for x in r if isinstance(x, dict)), {})
                yield (r[0], r[1], opt) if key == "slots" else (r[0], r[3], opt)

    def build(self, pc):
        """-> {node: (x, y, z, part, weight)}, [parts used], wheel radii, number of skipped expressions"""
        chosen, nodes, used, skipped, var = pc.get("parts", {}), {}, [], [0], {}; self.wheels = {}
        main = pc.get("mainPartName")
        if main not in self.parts: main = [k for k, v in self.parts.items() if v.get("slotType") == "main"][-1]

        def num(v):
            if isinstance(v, (int, float)): return float(v)
            if isinstance(v, str) and v in var: return num(var[v])
            skipped[0] += 1; return 0.0

        def walk(name, off, mov):
            p = self.parts.get(name)
            if not p: return
            used.append(name)
            for r in (p.get("variables") or [])[1:]:
                if isinstance(r, list) and len(r) > 4: var.setdefault(r[0], pc.get("vars", {}).get(r[0], r[4]))
            weight, o2 = 1.0, (0, 0, 0)
            for r in (p.get("nodes") or [])[1:]:
                if isinstance(r, dict):
                    if "nodeWeight" in r: weight = num(r["nodeWeight"])
                    if isinstance(r.get("nodeOffset"), dict): o2 = tuple(num(r["nodeOffset"].get(a, 0)) for a in "xyz")
                elif len(r) >= 4:
                    x, y, z = (num(v) for v in r[1:4]); s = (x > 0) - (x < 0)
                    w = next((num(q["nodeWeight"]) for q in r if isinstance(q, dict) and "nodeWeight" in q), weight)
                    nodes[r[0]] = (x + s * (off[0] + o2[0]) + mov[0], y + off[1] + o2[1] + mov[1], z + off[2] + o2[2] + mov[2], name, w)
            radius = None
            for r in (p.get("pressureWheels") or [])[1:]:
                if isinstance(r, dict): radius = r.get("radius", radius)
                elif len(r) > 4: self.wheels[r[0]] = [r[3], r[4], None]
            if radius is not None: self.radii = getattr(self, "radii", []) + [(name, num(radius))]
            for slot, default, opt in self.slots(p):
                child = chosen.get(slot, default)
                if child:
                    a = opt.get("nodeOffset") or {}; b = opt.get("nodeMove") or {}
                    walk(child, tuple(q + num(a.get(k, 0)) for q, k in zip(off, "xyz")), tuple(q + num(b.get(k, 0)) for q, k in zip(mov, "xyz")))
        walk(main, (0, 0, 0), (0, 0, 0))
        return nodes, used, skipped[0]

    def ground(self, nodes):
        """Height of the road in the vehicle's own coordinates, from the front hub and the largest tire radius (suspension at rest length)."""
        hub = min((nodes[n][2] for a, b, _ in self.wheels.values() for n in (a, b) if n in nodes and nodes[n][1] < 0), default=0)
        return hub - max((r for _, r in getattr(self, "radii", [])), default=0.38)   # 0.38: guess when no tire part is readable


if __name__ == "__main__":
    lib = Library(sys.argv[1], sys.argv[3] if len(sys.argv) > 3 else None)
    if sys.argv[2] == "?": print(*lib.configs(), sep="\n"); raise SystemExit
    nodes, used, skipped = lib.build(lib.config(sys.argv[2]))
    print(len(nodes), "nodes,", len(used), "parts,", skipped, "expressions skipped")
    front = min(p[1] for p in nodes.values())
    for k, p in sorted(nodes.items(), key=lambda q: q[1][1]):
        if p[1] < front + .9 and abs(p[0]) < .8: print(f"{k:8} {p[0]:6.2f} {p[1]:6.2f} {p[2]:5.2f} {p[4]:5.1f}  {p[3]}")
