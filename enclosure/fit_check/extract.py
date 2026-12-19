import sys, math, json
import os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "hardware", "scripts"))
from sexpr import parse, find, first
# The board to read: the committed one, or another (e.g. a freshly placed one) named on the command line.
PCB = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "hardware", "kicad", "watch_v1.kicad_pcb")
t = parse(open(PCB, encoding="utf-8").read())
xs=[];ys=[]
for g in find(t,"gr_line"):
    if str(first(g,"layer")[1])=="Edge.Cuts":
        for k in ("start","end"):
            p=first(g,k); xs.append(float(p[1])); ys.append(float(p[2]))
ox,oy=min(xs),min(ys); print("origin",ox,oy,max(xs)-ox,max(ys)-oy, file=sys.stderr)
out=[]
for fp in find(t,"footprint"):
    at=first(fp,"at"); fx,fy=float(at[1]),float(at[2]); fr=float(at[3]) if len(at)>3 else 0
    layer=str(first(fp,"layer")[1]); side="bottom" if layer.startswith("B") else "top"
    ref=None; fpname=str(fp[1])
    for p in find(fp,"property"):
        if p[1]=="Reference": ref=str(p[2])
    for p in find(fp,"fp_text"):                 # older KiCad files
        if p[1]=="reference" and ref is None: ref=str(p[2])
    def tr(x,y):
        t_=math.radians(fr); X=x*math.cos(t_)+y*math.sin(t_); Y=-x*math.sin(t_)+y*math.cos(t_)
        return fx+X-ox, fy+Y-oy
    boxes={}
    for kind in ("fp_rect","fp_line","fp_circle","fp_poly"):
        for g in find(fp,kind):
            L=str(first(g,"layer")[1])
            if "Fab" in L or "CrtYd" in L:
                key="fab" if "Fab" in L else "crt"
                pts=[]
                if kind=="fp_circle":
                    c=first(g,"center"); e=first(g,"end"); cx,cy=float(c[1]),float(c[2]); r=math.hypot(float(e[1])-cx,float(e[2])-cy)
                    pts=[(cx-r,cy-r),(cx+r,cy+r),(cx-r,cy+r),(cx+r,cy-r)]
                elif kind=="fp_poly":
                    for xy in find(first(g,"pts"),"xy"): pts.append((float(xy[1]),float(xy[2])))
                else:
                    s=first(g,"start"); e=first(g,"end"); pts=[(float(s[1]),float(s[2])),(float(e[1]),float(e[2])),(float(s[1]),float(e[2])),(float(e[1]),float(s[2]))]
                for x,y in pts: boxes.setdefault(key,[]).append(tr(x,y))
    pads=[]
    for p in find(fp,"pad"):
        pa=first(p,"at"); px,py=tr(float(pa[1]),float(pa[2])); dr=first(p,"drill")
        pads.append((str(p[1]),round(px,3),round(py,3), float(dr[1]) if dr and len(dr)>1 and str(dr[1])!="oval" else None))
    bb={k:[round(min(a for a,b in v),3),round(min(b for a,b in v),3),round(max(a for a,b in v),3),round(max(b for a,b in v),3)] for k,v in boxes.items()}
    out.append(dict(ref=ref,fp=fpname,side=side,x=round(fx-ox,3),y=round(fy-oy,3),rot=fr,bbox=bb,pads=pads))
json.dump(out,open("parts.json","w"),indent=1)
for o in sorted(out,key=lambda o:o["ref"]):
    print(o["ref"],o["side"],o["fp"].split(":")[-1][:34],o["x"],o["y"],o["rot"],o["bbox"].get("fab"),o["bbox"].get("crt"))
