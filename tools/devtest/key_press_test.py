"""Presses the eight keys for real (Windows SendInput, scan codes) and checks that each one calls its function of the unit, on both vehicles.
Run with the game started like for ingame_tests.py. It brings the game window to the front and types only while that window is in front."""
import ctypes, json, os, sys, time
from ctypes import wintypes as W
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ingame_tests import lua, ask, v, ST

U = ctypes.windll.user32
SCAN = {"shift": 0x2A, "alt": 0x38, "g": 0x22, "h": 0x23, "k": 0x25}
KEYS = [("shift g", "toggleArmed"), ("g", "deploy"), ("alt k", "toggleExtend"), ("shift k", "showStatus"), ("k", "raise"), ("alt g", "releaseTether"), ("shift h", "recoverNet"), ("alt h", "installNet")]
CONFIGS = {"ARtahoe21": "usgrappler_tib688_sheriff", "ARexplorer18": "usgrappler_tib688_belascosheriff"}


class Key(ctypes.Structure): _fields_ = [("vk", W.WORD), ("scan", W.WORD), ("flags", W.DWORD), ("time", W.DWORD), ("extra", ctypes.c_size_t)]
class Any(ctypes.Union): _fields_ = [("ki", Key), ("pad", ctypes.c_byte * 32)]
class Input(ctypes.Structure): _fields_ = [("type", W.DWORD), ("u", Any)]


def window(pid):
    found = []
    def see(h, _):
        p = W.DWORD(); U.GetWindowThreadProcessId(h, ctypes.byref(p))
        if p.value == pid and U.IsWindowVisible(h) and U.GetWindowTextLengthW(h): found.append(h)
        return True
    U.EnumWindows(ctypes.WINFUNCTYPE(W.BOOL, W.HWND, W.LPARAM)(see), 0); return found[0]


def send(key, up):
    i = Input(1, Any(ki=Key(0, SCAN[key], 8 | (2 if up else 0), 0, 0))); U.SendInput(1, ctypes.byref(i), ctypes.sizeof(i))


def press(combo, hwnd):
    if U.GetForegroundWindow() != hwnd: raise SystemExit("the game window is not in front, nothing typed")
    ks = combo.split()
    for k in ks: send(k, False); time.sleep(.08)
    for k in reversed(ks): send(k, True); time.sleep(.05)


if __name__ == "__main__":
    hwnd = window(int(sys.argv[1])); U.keybd_event(0x87, 0, 0, 0); U.keybd_event(0x87, 0, 2, 0)   # F24: Windows lets a process that typed change the front window
    U.ShowWindow(hwnd, 9); U.SetForegroundWindow(hwnd); time.sleep(1.5); bad = 0
    for model, pc in CONFIGS.items():
        lua(f'core_vehicles.replaceVehicle("{model}",{{config="/vehicles/{model}/{pc}.pc"}})'); time.sleep(6)
        names = json.dumps([f for _, f in KEYS]).replace("[", "{").replace("]", "}")
        v(f"local c={ST} ugKeys={{}} for _,n in ipairs({names}) do local f=c[n] c[n]=function(...) ugKeys[n]=(ugKeys[n] or 0)+1 return f(...) end end"); time.sleep(.5)
        for combo, fn in KEYS:
            press(combo, hwnd); time.sleep(3 if fn in ("deploy", "raise", "toggleExtend") else .6)
            got = ask("ugKeys"); ok = (got or {}).get(fn) == 1 if isinstance(got, dict) else False; bad += not ok; s = ask(f"{ST}.getStatus()")
            print("PASS" if ok else "FAIL", model, combo, "->", fn, "| state", s["state"], "arms", s["motion"], "out %.2f m" % s["extension"], flush=True)
    sys.exit(bad > 0)
