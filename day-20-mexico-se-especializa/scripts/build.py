from pathlib import Path
from zipfile import ZipFile
import hashlib
import json

import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import RegularPolygon
import numpy as np
import pandas as pd
from pyproj import CRS, Transformer
from shapely.geometry import Polygon

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data/source"
OUTPUT = ROOT / "data/processed"
DISTANCE = 24000
RADIUS = DISTANCE / np.sqrt(3)
ROW_HEIGHT = RADIUS * 1.5
CRS_AEA = CRS.from_proj4("+proj=aea +lat_1=17.5 +lat_2=29.5 +lat_0=23 +lon_0=-102 +datum=WGS84 +units=m")
PROJECT = Transformer.from_crs(4326, CRS_AEA, always_xy=True)
SECTORS = {
    "11": ("Agro, pesca y silvicultura", "#6d7d2c"),
    "21": ("Minería", "#953c54"),
    "22": ("Agua, electricidad y gas", "#377cb3"),
    "23": ("Construcción", "#c4952b"),
    "31": ("Manufacturas", "#61429d"),
    "43": ("Comercio mayorista", "#d26a29"),
    "46": ("Comercio minorista", "#e5bd56"),
    "48": ("Transporte y almacenamiento", "#297589"),
    "51": ("Información y medios", "#5572ca"),
    "52": ("Servicios financieros", "#915aaf"),
    "53": ("Inmobiliarios y alquiler", "#b959a8"),
    "54": ("Servicios profesionales", "#565283"),
    "55": ("Corporativos", "#879b74"),
    "56": ("Apoyo a negocios y residuos", "#a47759"),
    "61": ("Educación", "#478770"),
    "62": ("Salud y asistencia social", "#c5416b"),
    "71": ("Cultura, deporte y recreación", "#499ab1"),
    "72": ("Alojamiento y alimentos", "#bd533d"),
    "81": ("Otros servicios", "#79879a"),
    "93": ("Gobierno y justicia", "#25596d"),
}
PAPER, INK, MUTED, GRAY = "#f7f3eb", "#20302e", "#4c5d56", "#d2d0c4"


def aggregate():
    parts = []
    national = []
    manifest = []
    ids = []
    suffixes = [f"{n:02d}" for n in range(1, 15)] + ["15_1", "15_2"] + [f"{n:02d}" for n in range(16, 33)]
    for suffix in suffixes:
        state = suffix[:2]
        path = SOURCE / f"denue_{suffix}_csv.zip"
        with ZipFile(path) as archive:
            metadata = next(name for name in archive.namelist() if name.endswith("metadatos_denue.txt"))
            if "11_2026" not in archive.read(metadata).decode("latin1"):
                raise ValueError(f"Edición del DENUE distinta de 11/2026 en {path.name}")
            table = next(name for name in archive.namelist() if name.startswith("conjunto_de_datos/") and name.endswith(".csv"))
            with archive.open(table) as source:
                frame = pd.read_csv(source, encoding="latin1", usecols=["ID", "CVE_ENT", "CODIGO_ACT", "LATITUD", "LONGITUD"], dtype={"CVE_ENT": str, "CODIGO_ACT": str})
        if not frame.CVE_ENT.eq(state).all() or not frame.ID.is_unique or frame.ID.isna().any():
            raise ValueError(f"Registros estatales inconsistentes en {path.name}")
        ids.append(frame.ID.to_numpy(dtype=np.int64))
        sector = frame.CODIGO_ACT.str[:2].replace({"32":"31","33":"31","49":"48"})
        if not sector.isin(SECTORS).all():
            raise ValueError(f"Códigos SCIAN inesperados en {path.name}")
        national.append(sector.value_counts())
        valid = frame.LATITUD.between(13, 34) & frame.LONGITUD.between(-119, -85)
        x, y = PROJECT.transform(frame.loc[valid, "LONGITUD"], frame.loc[valid, "LATITUD"])
        even_row = np.rint(y / (2 * ROW_HEIGHT)).astype(int) * 2
        odd_row = np.rint((y / ROW_HEIGHT - 1) / 2).astype(int) * 2 + 1
        even_col = np.rint(x / DISTANCE).astype(int)
        odd_col = np.rint(x / DISTANCE - .5).astype(int)
        even_distance = (x - even_col * DISTANCE)**2 + (y - even_row * ROW_HEIGHT)**2
        odd_distance = (x - (odd_col + .5) * DISTANCE)**2 + (y - odd_row * ROW_HEIGHT)**2
        odd = odd_distance < even_distance
        assignments = pd.DataFrame({"fila":np.where(odd,odd_row,even_row),
                                    "columna":np.where(odd,odd_col,even_col),
                                    "sector":sector[valid].to_numpy()})
        parts.append(assignments.value_counts().rename("establecimientos"))
        with path.open("rb") as stream:
            sha = hashlib.file_digest(stream, "sha256").hexdigest()
        manifest.append(dict(entidad=state, registros=len(frame), localizados=int(valid.sum()), sha256=sha,
                             url=f"https://www.inegi.org.mx/contenidos/masiva/denue/{path.name}"))
        print(state, len(frame), int(valid.sum()), flush=True)
    all_ids = np.concatenate(ids)
    if len(all_ids) != 6_148_247 or len(np.unique(all_ids)) != len(all_ids):
        raise ValueError("El total de establecimientos únicos difiere del boletín del DENUE 11/2026")
    baseline = pd.concat(national).groupby(level=0).sum().sort_index()
    counts = pd.concat(parts).groupby(level=[0,1,2]).sum().reset_index()
    assert counts.establecimientos.sum() == sum(row["localizados"] for row in manifest)
    return counts, baseline, manifest


def select_hexagons(counts, baseline):
    totals = counts.groupby(["fila","columna"],as_index=False).establecimientos.sum().rename(columns={"establecimientos":"total_hex"})
    counts = counts.merge(totals, on=["fila","columna"], validate="many_to_one")
    counts["proporcion_local"] = counts.establecimientos / counts.total_hex
    counts["proporcion_nacional"] = counts.sector.map(baseline / baseline.sum())
    counts["cociente"] = counts.proporcion_local / counts.proporcion_nacional
    eligible = counts.query("total_hex >= 50 and establecimientos >= 10 and proporcion_local >= .03 and cociente >= 1.30")
    winners = eligible.sort_values(["cociente","establecimientos","sector"], ascending=[False,False,True]).drop_duplicates(["fila","columna"])
    totals = totals.merge(winners[["fila","columna","sector","establecimientos","cociente"]],
                          on=["fila","columna"], how="left", validate="one_to_one")
    totals["actividad"] = totals.sector.map({k: v[0] for k,v in SECTORS.items()})
    totals["hex_id"] = totals.fila.astype(str) + "_" + totals.columna.astype(str)
    counts["hex_id"] = counts.fila.astype(str) + "_" + counts.columna.astype(str)
    angles = np.deg2rad(np.arange(30,390,60))
    offsets = RADIUS * np.column_stack([np.cos(angles),np.sin(angles)])
    centers = np.column_stack([(totals.columna + (totals.fila % 2)*.5)*DISTANCE, totals.fila*ROW_HEIGHT])
    hexagons = gpd.GeoDataFrame(totals, geometry=[Polygon(center + offsets) for center in centers], crs=CRS_AEA)
    return hexagons, counts


def render(hexagons, states, baseline):
    fig = plt.figure(figsize=(8,10),dpi=135,facecolor=PAPER)
    def label(x,y,string,size,color=INK,weight="normal"):
        fig.text(x,y,string,fontsize=size,color=color,weight=weight,va="top")

    label(.062,.950,"#30DAYMAPCHALLENGE 2026     /     DÍA 20     /     HEXÁGONOS",9,"#496553","bold")
    label(.057,.907,"México se",44,INK,"bold")
    label(.057,.844,"especializa",44,INK,"bold")
    label(.062,.764,"Qué actividad destaca en cada zona frente al promedio nacional",11.5,MUTED)
    ax = fig.add_axes([.045,.335,.91,.40],facecolor=PAPER)
    states.plot(ax=ax, color="#ebe7db", linewidth=0)
    states.boundary.plot(ax=ax, color="#b5b9aa", linewidth=.48)
    hexagons.plot(ax=ax,color=hexagons.sector.map({k:v[1] for k,v in SECTORS.items()}).fillna(GRAY),
                  edgecolor=PAPER,linewidth=.15)
    x0,y0,x1,y1=states.total_bounds
    ax.set(xlim=(x0-38000,x1+38000),ylim=(y0-35000,y1+35000))
    ax.set_axis_off()

    label(.062,.325,"SECTOR CON MAYOR ESPECIALIZACIÓN RELATIVA",9,INK,"bold")
    sectors = [SECTORS[key] for key in SECTORS if key in set(hexagons.sector)]
    sectors.append(("Sin sector destacado",GRAY))
    for index,(title,color) in enumerate(sectors):
        col,row = index%3,index//3
        x,y = .069+col*.30,.292-row*.025
        fig.add_artist(RegularPolygon((x,y-.006),numVertices=6,radius=.006,
                                     transform=fig.transFigure,color=color))
        label(x+.015,y,title,7.3)
    main_count=f"{int(baseline.sum()):,}".replace(","," ")
    cell_count=f"{hexagons.sector.notna().sum():,}".replace(","," ")
    label(.062,.093,f"{main_count} establecimientos en la base nacional  ·  {cell_count} hexágonos con sector destacado",9,INK,"bold")
    label(.062,.068,"INEGI · DENUE, noviembre de 2026 y Marco Geoestadístico 2025  |  Hexágonos de 24 km entre caras",7.4,MUTED)
    label(.062,.047,"Se compara la proporción local de cada sector con su proporción nacional.",7.4,MUTED)
    fig.savefig(ROOT/"maps/mexico-se-especializa.png")
    fig.savefig(ROOT/"maps/mexico-se-especializa.svg")
    plt.close(fig)


def main():
    OUTPUT.mkdir(exist_ok=True)
    counts,baseline,manifest = aggregate()
    hexagons,counts = select_hexagons(counts,baseline)
    states = gpd.read_file(SOURCE/"marco-2025-entidades.zip").to_crs(CRS_AEA)
    assert len(states)==32
    target = OUTPUT/"mexico-se-especializa.gpkg"
    hexagons.to_file(target,layer="hexagonos",index=False)
    states.to_file(target,layer="entidades",index=False)
    counts.to_csv(OUTPUT/"sectores-por-hexagono.csv",index=False)
    baseline.rename("establecimientos").rename_axis("sector").to_csv(OUTPUT/"referencia-nacional.csv")
    (OUTPUT/"fuentes-denue.json").write_text(json.dumps(manifest,indent=2)+"\n")
    render(hexagons,states,baseline)
    print("total",int(baseline.sum()),"localizados",int(counts.establecimientos.sum()),
          "celdas",len(hexagons),"destacadas",int(hexagons.sector.notna().sum()))
    print(hexagons.actividad.value_counts().to_string())


if __name__=="__main__":
    main()
