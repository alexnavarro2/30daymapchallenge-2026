"""Build the map and GIS layers from the archived iNaturalist sample and counts."""
import csv
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.path import Path as PlotPath
from matplotlib.patches import PathPatch
import numpy as np
from openpyxl import load_workbook
from pyproj import Transformer
import shapefile
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PAPER, INK, MUTED, GREEN = "#f5f2e8", "#15392f", "#425950", "#107e64"


def write_geojson(path, features):
    path.write_text(json.dumps(dict(type="FeatureCollection", features=features), ensure_ascii=False)+"\n")


def state_features(by_code, ax):
    reverse = Transformer.from_crs(6372, 4326, always_xy=True)
    mercator = Transformer.from_crs(6372, 3857, always_xy=True)
    with ZipFile(ROOT/"data/source/marco-2025-entidades.zip") as source:
        parts = {ext: BytesIO(source.read(f"00ent.{ext}")) for ext in ("shp", "shx", "dbf")}
        boundaries = shapefile.Reader(**parts, encoding="cp1252")
        for shape_record in boundaries.iterShapeRecords():
            code = str(shape_record.record["CVE_ENT"]).zfill(2)
            geometry = shape_record.shape.__geo_interface__
            rings = geometry["coordinates"]
            polygons = [rings] if geometry["type"] == "Polygon" else rings
            geo_polygons = []
            for polygon in polygons:
                paths = []
                geo_rings = []
                for ring in polygon:
                    xy = np.asarray(ring)
                    mx, my = mercator.transform(xy[:,0], xy[:,1])
                    paths.append(PlotPath(np.column_stack((mx, my)), closed=True))
                    geo_rings.append(list(zip(*reverse.transform(xy[:,0],xy[:,1]))))
                geo_polygons.append(geo_rings)
                ax.add_patch(PathPatch(PlotPath.make_compound_path(*paths), facecolor="#dfdfcd",
                                       edgecolor="none"))
                ax.add_patch(PathPatch(PlotPath.make_compound_path(*paths), facecolor="none",
                                       edgecolor="#586e60", alpha=.45, linewidth=.38, zorder=4))
            yield dict(type="Feature", properties=by_code[code],
                       geometry=dict(type="MultiPolygon", coordinates=geo_polygons))


def population():
    workbook = load_workbook(ROOT/"data/source/eic2025_vivienda.xlsx",
                             read_only=True, data_only=True)
    try:
        totals = [(label, int(occupants)) for label, group, estimator, _, occupants
                  in workbook["02"].iter_rows(max_col=5, values_only=True)
                  if group == "Total" and estimator == "Valor"]
    finally:
        workbook.close()
    by_code = {label[:2]: count for label, count in totals[1:]}
    assert set(by_code) == {f"{i:02d}" for i in range(1,33)}
    assert totals[0][1] == sum(by_code.values()) == 130393389
    return by_code


def main():
    source = json.loads((ROOT/"data/source/naturalista.json").read_text())
    states = source["estados"]
    by_code = {s["cve"]: {k:v for k,v in s.items() if k!="muestra"} for s in states}
    inhabitants = population()
    for code, state in by_code.items():
        state["poblacion_eic_2025"] = inhabitants[code]
        state["observaciones_por_100"] = 100 * state["observaciones"] / inhabitants[code]
    ranked = sorted(by_code.values(), key=lambda s: s["observaciones_por_100"], reverse=True)
    for rank, state in enumerate(ranked,1):
        by_code[state["cve"]]["posicion"] = rank
    out = ROOT/"data/processed"
    out.mkdir(parents=True, exist_ok=True)
    maps = ROOT/"maps"
    maps.mkdir(exist_ok=True)
    records = {}
    for state in states:
        for item in state["muestra"]:
            row = records.setdefault(item["id"], {**item, "consultas": []})
            row["consultas"].append(state["cve"])
    points = []
    for row in records.values():
        coordinates = row.pop("coordenadas")
        points.append(dict(type="Feature", properties=row,
                           geometry=dict(type="Point", coordinates=coordinates)))
    write_geojson(out/"observaciones.geojson", points)
    summary = sorted(by_code.values(), key=lambda s:s["posicion"])
    with (out/"ranking-estatal.csv").open("w",newline="") as dest:
        writer = csv.DictWriter(dest, fieldnames=list(summary[0]))
        writer.writeheader()
        writer.writerows(summary)

    fig = plt.figure(figsize=(8,10),dpi=135,facecolor=PAPER)
    fig.text(.06,.945,"30DAYMAPCHALLENGE 2026  /  DÍA 16  /  MAPA COLABORATIVO",
             color=GREEN,fontsize=10,weight="bold")
    fig.text(.058,.877,"México en foco",color=INK,fontsize=48,weight="bold")
    fig.text(.061,.831,"Observaciones de naturaleza con foto e identificación comunitaria",
             color=MUTED,fontsize=11.4)
    ax = fig.add_axes([.045,.358,.91,.46],facecolor=PAPER)
    features = list(state_features(by_code, ax))
    assert len(features)==len(by_code)==32
    write_geojson(out/"entidades.geojson", features)
    sample_meta = json.loads((ROOT/"data/source/naturalista-puntos.json").read_text())
    sample = pd.read_csv(ROOT/"data/source/naturalista-puntos.csv.gz")
    assert len(sample) == sample.observation_uuid.nunique() == sample_meta["count"]
    assert 10 * len(sample) >= sample_meta["baseline_state_total"]
    forward = Transformer.from_crs(4326,3857,always_xy=True)
    x,y = forward.transform(sample.longitude.to_numpy(),sample.latitude.to_numpy())
    ax.scatter(x,y,s=.42,c=GREEN,alpha=.14,linewidths=0,rasterized=True,zorder=3)
    ax.autoscale_view()
    ax.set_aspect("equal")
    ax.set_axis_off()
    fig.text(.061,.369,"Verde más oscuro · Más observaciones superpuestas",
             color=MUTED,fontsize=8)
    fig.text(.061,.342,"OBSERVACIONES POR CADA 100 HABITANTES",
             color=INK,fontsize=10,weight="bold")
    for i,(title,group) in enumerate([("ENTIDADES QUE MÁS COLABORAN",ranked[:5]),
                                      ("ENTIDADES QUE MENOS COLABORAN",ranked[:-6:-1])]):
        left = .061+.48*i
        fig.text(left,.307,title,color=GREEN,fontsize=9.1,weight="bold")
        for j,state in enumerate(group):
            y = .275-.031*j
            fig.text(left,y,state["entidad"],color=INK,fontsize=10)
            fig.text(left+.39,y,f'{state["observaciones_por_100"]:.0f}',
                     color=GREEN,fontsize=10,weight="bold",ha="right")
    fig.text(.061,.109,f"{len(sample):,} observaciones dibujadas como puntos · {len(sample)/sample_meta['baseline_state_total']:.1%} del total de referencia.",
             color=MUTED,fontsize=8)
    fig.text(.061,.078,"iNaturalist · Puntos del archivo abierto del 27 nov · Conteos al 7 dic 2026.",
             color=MUTED,fontsize=8)
    fig.text(.061,.050,"INEGI · Encuesta Intercensal 2025, población en viviendas particulares habitadas.",
             color=MUTED,fontsize=8)
    fig.text(.061,.026,"Límites · INEGI, Marco Geoestadístico 2025.",color=MUTED,fontsize=8)
    for ext in ("png","svg"):
        fig.savefig(maps/f"dia-16-mexico-en-foco.{ext}",dpi=135)
    plt.close(fig)
    print(ranked[0]["entidad"],ranked[0]["observaciones"],
          ranked[-1]["entidad"],ranked[-1]["observaciones"],len(points))


if __name__ == "__main__":
    main()
