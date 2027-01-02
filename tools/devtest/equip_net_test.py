"""The question in a BeamMP session, with stand-ins for the three BeamMP functions it uses (no server involved). Usage: python equip_net_test.py"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import equip_tests as E, ingame_tests as I
from ingame_tests import lua

lua("rawset(_G,'ugEdits',0) rawset(_G,'ugOwn',true) rawset(_G,'ugServer',false) rawset(_G,'MPCoreNetwork',{isMPSession=function() return true end}) "
    "rawset(_G,'MPVehicleGE',{getServerVehicleID=function() return ugServer and '0-0' or nil end,isOwn=function() return ugOwn end,sendVehicleEdit=function() ugEdits=ugEdits+1 end}) return 1")
try:
    r = {}
    E.spawn("ARtahoe21", "/vehicles/ARtahoe21/bcso.pc"); r["not asked before the server knows the car"] = not E.until(E.shown, 4)
    lua("ugServer=true"); r["asked then"] = bool(E.until(E.shown, 3))
    pid = int(lua("return be:getPlayerVehicleID(0)")); lua(f"{E.X}.answer({pid},true)"); E.until(lambda: I.st().get("state"), 10); time.sleep(1)
    r["fitted"] = E.parts()["parts"].get("ARtahoe21_mod") == "usgrappler_tib688_ARtahoe21"; r["sent to the others once"] = lua("return ugEdits") == "1"
    lua("ugOwn=false"); E.spawn("ARexplorer18", "/vehicles/ARexplorer18/belascosheriff.pc"); r["not asked for another player's car"] = not E.until(E.shown, 4)
finally: lua("rawset(_G,'MPVehicleGE',nil) rawset(_G,'MPCoreNetwork',nil) return 1")
for k, x in r.items(): print("PASS" if x else "FAIL", k)
