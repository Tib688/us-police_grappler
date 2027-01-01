"""Counts strap pieces that really cut through a body triangle of the caught car or of the police truck, every 6th frame.
Independent of the contact code: it uses the moving, deformed triangles. Triangles of and next to the wheels are left out,
because the net is meant to lie there."""

LUA = '''rawset(_G,'ugCross',{t={},n=0}) local pid,tid=be:getPlayerVehicleID(0),%d local pd,td=core_vehicle_manager.getVehicleData(pid).vdata,core_vehicle_manager.getVehicleData(tid).vdata
local nm={} for _,n in pairs(pd.nodes) do if n.name then nm[n.name]=n.cid end end
local segs={} for _,b in pairs(pd.beams) do local a,c=pd.nodes[b.id1],pd.nodes[b.id2] if a and c and a.name and c.name then local x,y=tostring(a.name),tostring(c.name) local k
 if x:find('^ugt%%d+_0') and y:find('^ugt%%d+_0') then k='tether' elseif x:find('^ug[ny]') and y:find('^ug[ny]') or (x:find('^ugt') and y:find('^ugy')) then k='net' end if k then segs[#segs+1]={b.id1,b.id2,k,x..'-'..y} end end end
local function near(d,t) for _,x in pairs(d.wheels or {}) do local a,b=d.nodes[x.node1],d.nodes[x.node2] if a and b then a,b=vec3(a.pos),vec3(b.pos) local m=(a+b)*.5 local ax=(b-a):normalized() local hw=(x.tireWidth or .2)/2+.06
 local p,q,r=vec3(d.nodes[t.id1].pos),vec3(d.nodes[t.id2].pos),vec3(d.nodes[t.id3].pos) for i=0,8 do for j=0,8-i do local c=p*(i/8)+q*(j/8)+r*(1-(i+j)/8)-m local s=c:dot(ax) if math.abs(s)<hw and (c-ax*s):length()<x.radius+.06 then return true end end end end end end
local function tris(d,own) local w={} for _,x in pairs(d.wheels or {}) do for _,l in ipairs{'treadNodes','nodes','hubNodes','hubSideNodes'} do for _,n in pairs(type(x[l])=='table' and x[l] or {}) do w[type(n)=='table' and n.cid or n]=true end end end local o={}
 for _,t in pairs(d.triangles or {}) do if t.id1 and not(w[t.id1] or w[t.id2] or w[t.id3]) and t.triangleType~=1 then local n=tostring(d.nodes[t.id1].name) if (own or not near(d,t)) and not (own and n:find('^ug[nty]')) and not n:find('^ug[ty]') then o[#o+1]={t.id1,t.id2,t.id3} end end end return o end
local T,P=tris(td),tris(pd,true) ugCross.tri={#T,#P,#segs} local c=0
local function hit(a,b,p,q,r) local e1,e2=q-p,r-p local d=b-a local h=d:cross(e2) local det=e1:dot(h) if math.abs(det)<1e-9 then return end local f=1/det local s=a-p local u=f*s:dot(h) if u<0 or u>1 then return end local g=s:cross(e1) local vv=f*d:dot(g) if vv<0 or u+vv>1 then return end local t=f*e2:dot(g) return t>0.02 and t<0.98 end
%s.follow=function() c=c+1 if c%%6~=0 then return end local p,o=getObjectByID(pid),getObjectByID(tid) if not o then return end
 local function run(veh,list,tag) local np={} local function g(n) local x=np[n] if not x then x=vec3(veh:getNodeAbsPositionXYZ(n)) np[n]=x end return x end
  local cen={} for i,t in ipairs(list) do cen[i]=g(t[1]) end
  for _,s in ipairs(segs) do local a,b=vec3(p:getNodeAbsPositionXYZ(s[1])),vec3(p:getNodeAbsPositionXYZ(s[2])) local m=(a+b)*.5 for i,t in ipairs(list) do if cen[i]:squaredDistance(m)<1.5 and hit(a,b,cen[i],g(t[2]),g(t[3])) then local k=tag..' '..s[3] ugCross.t[k]=(ugCross.t[k] or 0)+1 break end end end end
 run(o,T,'target') run(p,P,'truck') ugCross.n=ugCross.n+1 end return 1'''


def start(lua, rig, target): lua("ugCross=nil return 1"); lua(LUA % (target, rig))


def stop(lua, rig):
    """Average number of cut strap pieces per sampled frame: {"target net": x, "target tether": x, "truck net": x, ...}"""
    import json
    r = json.loads(lua("return jsonEncode(ugCross)")); lua(f"{rig}.follow=nil return 1")
    return {k: round(n / max(1, r["n"]), 2) for k, n in r["t"].items()}, r["n"]
