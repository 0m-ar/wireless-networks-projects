"""
Builds a Sionna RT (Mitsuba 3) scene of An-Najah National University - New Campus (Nablus)
directly from OpenStreetMap data, without Blender.

Input : osm_najah.json  (buildings, roads, campus boundary; local ENU metres, origin
        32.2282 N, 35.2222 E), exported from the OSM API (api.openstreetmap.org/api/0.6/map).
Output: najah_scene/najah.xml + meshes/*.ply  ->  sionna.rt.load_scene("najah_scene/najah.xml")

Heights: OSM building:levels x 3.5 m when tagged; otherwise 4 levels for campus
faculties (building=college or named), 3 levels for other buildings.
"""
import json, os, numpy as np, trimesh
from shapely.geometry import Polygon
from shapely.validation import make_valid

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "najah_scene")
os.makedirs(os.path.join(OUT, "meshes"), exist_ok=True)
d = json.load(open(os.path.join(HERE, "osm_najah.json")))

LEVEL_H = 3.5
groups = {"concrete": [], "brick": []}
meta = []
for b in d["blds"]:
    pts = b["p"]
    if len(pts) < 3:
        continue
    if pts[0] != pts[-1]:
        pts = pts + [pts[0]]
    poly = make_valid(Polygon(pts))
    if poly.geom_type == "MultiPolygon":
        poly = max(poly.geoms, key=lambda g: g.area)
    if poly.geom_type != "Polygon" or poly.area < 15:
        continue
    lv = b.get("lv")
    try:
        lv = float(lv) if lv is not None else None
    except ValueError:
        lv = None
    if lv is None or lv <= 0:
        lv = 4 if (b.get("b") in ("college", "rel") or b.get("n")) else 3
    h = float(b["h"]) if b.get("h") else lv * LEVEL_H
    m = trimesh.creation.extrude_polygon(poly, height=h)
    mat = "brick" if b.get("b") == "residential" else "concrete"
    groups[mat].append(m)
    c = poly.centroid
    meta.append(dict(name=b.get("n"), x=c.x, y=c.y, h=h, area=poly.area, mat=mat))

shapes = []
for mat, ms in groups.items():
    if not ms:
        continue
    mesh = trimesh.util.concatenate(ms)
    fn = f"meshes/buildings_{mat}.ply"
    mesh.export(os.path.join(OUT, fn))
    shapes.append((f"buildings_{mat}", fn, mat))

# ground plane covering the OSM extract
X, Y = 1000.0, 760.0
ground = trimesh.Trimesh(vertices=[[-X/2, -Y/2, 0], [X/2, -Y/2, 0], [X/2, Y/2, 0], [-X/2, Y/2, 0]],
                         faces=[[0, 1, 2], [0, 2, 3]])
ground.export(os.path.join(OUT, "meshes/ground.ply"))
shapes.append(("ground", "meshes/ground.ply", "concrete"))   # paved campus; ITU ground models stop at 10 GHz

mats = {"concrete": 0.3, "brick": 0.2}
xml = ['<scene version="2.1.0">']
for m, t in mats.items():
    xml.append(f'  <bsdf type="itu-radio-material" id="{m}">\n    <string name="type" value="{m}"/>\n'
               f'    <float name="thickness" value="{t}"/>\n  </bsdf>')
for sid, fn, mat in shapes:
    xml.append(f'  <shape type="ply" id="mesh-{sid}">\n    <string name="filename" value="{fn}"/>\n'
               f'    <boolean name="face_normals" value="true"/>\n    <ref id="{mat}" name="bsdf"/>\n  </shape>')
xml.append("</scene>")
open(os.path.join(OUT, "najah.xml"), "w").write("\n".join(xml))
json.dump(dict(buildings=meta, campus=d["campus"], roads=d["roads"]),
          open(os.path.join(OUT, "najah_meta.json"), "w"))
print(f"{len(meta)} buildings, heights {min(m['h'] for m in meta):.1f}-{max(m['h'] for m in meta):.1f} m")
