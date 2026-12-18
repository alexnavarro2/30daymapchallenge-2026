"""Join official 2025 EIC estimates to the INEGI municipal geography."""
from pathlib import Path
import json
import zipfile
import numpy as np
import pandas as pd
import geopandas as gpd

ROOT = Path(__file__).resolve().parents[1]
source = ROOT / "data/source"
output = ROOT / "data/processed"
output.mkdir(exist_ok=True)
with zipfile.ZipFile(source / "eic2025-105.zip") as z:
    with z.open("conjunto_de_datos/conjunto_datos_eic2025_105.csv") as f:
        raw = pd.read_csv(f, encoding="latin1", dtype={"CVEGEO": str, "CVE_ENT": str, "CVE_MUN": str, "CVE_LOC": str}, usecols=["CVEGEO","CVE_ENT","CVE_MUN","CVE_LOC","NOM_ENT","NOM_MUN","ESTIMADOR","POBTOT"])
values = raw[raw.ESTIMADOR.eq("Valor")].copy()
national = int(values.loc[values.CVEGEO.eq("000000000"), "POBTOT"].iloc[0])
table = values[(values.CVE_MUN != "000") & (values.CVE_LOC == "0000")].copy()
table["CVEGEO"] = table.CVEGEO.str[:5]
table["POBTOT"] = pd.to_numeric(table.POBTOT, errors="raise").astype(int)
assert len(table) == 2478 and table.CVEGEO.is_unique
assert table.POBTOT.sum() == national == 130393389
municipal = gpd.read_file(f"zip://{source / 'marco-2025-municipios.zip'}").to_crs(6372)
merged = municipal[["CVEGEO","geometry"]].merge(table, on="CVEGEO", validate="one_to_one")
assert len(merged) == len(table) == len(municipal)
merged = merged.sort_values("POBTOT", ascending=False).reset_index(drop=True)
rep = merged.geometry.representative_point()
merged["x_m"] = rep.x
merged["y_m"] = rep.y
# Geographic positions are nudged onto a fine lattice, prioritising large cities.
x = (rep.x.to_numpy() - 2500000) / 100000
y = (rep.y.to_numpy() - 1200000) / 100000
stepx, stepy = .08, .10
offsets = sorted(((i,j) for i in range(-35,36) for j in range(-35,36)),
                 key=lambda ij: (ij[0]*stepx)**2 + (ij[1]*stepy)**2)
used = set()
positions = []
for px, py in zip(x,y):
    a,b = round(px/stepx), round(py/stepy)
    for dx,dy in offsets:
        cell = a+dx,b+dy
        if cell not in used:
            used.add(cell)
            positions.append((cell[0]*stepx,cell[1]*stepy))
            break
assert len(positions)==len(merged)
merged[["x_scene","y_scene"]] = positions
merged["nudge_km"] = np.hypot(merged.x_scene-x, merged.y_scene-y)*100
# A square-root transform maintains visibility while retaining the order of population.
merged["altura"] = .12 + 1.70*np.sqrt(merged.POBTOT/merged.POBTOT.max())
merged["inicio_caida"] = 13 + np.rint(78*(merged.x_scene-merged.x_scene.min())/(merged.x_scene.max()-merged.x_scene.min())).astype(int)
merged["clase"] = pd.cut(merged.POBTOT, [-1,9999,49999,199999,999999,np.inf],labels=["0–9,999","10,000–49,999","50,000–199,999","200,000–999,999","1,000,000+"])
columns=["CVEGEO","CVE_ENT","NOM_ENT","NOM_MUN","POBTOT","x_m","y_m","x_scene","y_scene","nudge_km","altura","inicio_caida","clase"]
merged[columns].to_csv(output / "domino-municipios.csv",index=False)
gpkg=output/"domino-municipios.gpkg"
if gpkg.exists():
    gpkg.unlink()
cartographic = merged.copy()
cartographic["geometry"] = cartographic.geometry.simplify(250,preserve_topology=True)
cartographic.to_file(gpkg,layer="municipios_generalizados_250m",driver="GPKG")
points=gpd.GeoDataFrame(merged[columns].copy(),geometry=rep,crs=6372)
points.to_file(output/"domino-municipios.gpkg",layer="referencias_geograficas",driver="GPKG")
states = gpd.read_file(f"zip://{source / 'marco-2025-entidades.zip'}").to_crs(6372)
rings=[]
for row in states.itertuples():
    geometry=row.geometry.simplify(4500,preserve_topology=True)
    polys=list(geometry.geoms) if geometry.geom_type=="MultiPolygon" else [geometry]
    for poly in polys:
        if poly.area<6e6: continue
        rings.append({"state":row.CVE_ENT,"xy":[[(a-2500000)/100000,(b-1200000)/100000] for a,b in poly.exterior.coords[:-1]]})
(output/"base-escena.json").write_text(json.dumps(rings))
audit={"municipios":len(merged),"poblacion":int(merged.POBTOT.sum()),"desplazamiento_mediano_km":float(merged.nudge_km.median()),"desplazamiento_max_km":float(merged.nudge_km.max()),"top5":merged[["NOM_MUN","NOM_ENT","POBTOT"]].head().to_dict("records")}
(output/"auditoria.json").write_text(json.dumps(audit,ensure_ascii=False,indent=2))
print(json.dumps(audit,ensure_ascii=False,indent=2))
