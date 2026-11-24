"""Generate the Sonora highway poster and GIS summaries from both INEGI ZIPs."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import geopandas as gpd
import shapely
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from pyproj import Geod

ROOT = Path(__file__).resolve().parents[1]
GPKG = "conjunto_de_datos/rnc2025.gpkg"
SHAPE = "conjunto_de_datos/26ent.shp"
MAP_CRS = "+proj=aeqd +lat_0=29.7 +lon_0=-111 +datum=WGS84 +units=m +no_defs"
ADMIN = {
    "Federal": "#ffb46a", "Estatal": "#62ded4", "Municipal": "#b797ff",
    "Otro administrador": "#e7cf9c", "Sin dato / N/A": "#a6b9c9",
}
SURFACES = {
    "Asfalto": "#66d9cc", "Concreto": "#9faaff", "Bloques": "#c1aeed",
    "Grava": "#edc18b", "Tierra": "#f2a36a", "Sin dato / N/A": "#a6b9c9",
}
BG, INK, MUTED = "#101e2c", "#f6f2e8", "#adbfca"


def extract_sources(destination):
    source = ROOT / "data/source"
    with ZipFile(source / "RNC_2025_INEGI.gpk.zip") as z:
        z.extract(GPKG, destination)
    with ZipFile(source / "Marco_Geoestadistico_2025_Sonora.zip") as z:
        for suffix in (".shp", ".shx", ".dbf", ".cpg", ".prj"):
            z.extract(str(Path(SHAPE).with_suffix(suffix)), destination)


def normalize(series):
    return series.fillna("").str.strip().str.lower().str.capitalize()


def load_roads(source):
    boundary = gpd.read_file(source / SHAPE)
    if len(boundary) != 1 or str(boundary.iloc[0]["CVEGEO"]) != "26":
        raise ValueError("Expected the single Sonora boundary (26)")
    boundary.geometry = boundary.geometry.make_valid()
    region = boundary.to_crs(6365)
    roads = gpd.read_file(source / GPKG, layer="red_vial",
                          bbox=tuple(region.total_bounds),
                          where="TIPO_VIAL IN ('Carretera', 'Camino')")
    if roads.crs != region.crs or roads.empty:
        raise ValueError("Roads must be nonempty in the expected CRS")
    if roads.ID_RED.isna().any() or roads.ID_RED.duplicated().any():
        raise ValueError("Expected one input row per ID_RED")
    area = region.geometry.iloc[0]
    shapely.prepare(area)
    roads = roads.loc[shapely.intersects(area, roads.geometry.array)].copy()
    crossing = ~shapely.covers(area, roads.geometry.array)
    roads.loc[crossing, "geometry"] = shapely.intersection(area, roads.loc[crossing].geometry.array)
    # A boundary touch can produce a point alongside a valid line fragment.
    mixed = roads.geom_type.eq("GeometryCollection")
    roads.loc[mixed, "geometry"] = roads.loc[mixed, "geometry"].map(
        lambda geom: shapely.union_all([part for part in geom.geoms
                                       if part.geom_type in ("LineString", "MultiLineString")])
    )
    roads = roads.loc[roads.geom_type.isin(["LineString", "MultiLineString"])].copy()
    print(f"Recorte: {len(roads):,} tramos lineales", flush=True)
    geographic = roads.to_crs(4326)
    measure = Geod(ellps="WGS84")
    roads["km_sonora"] = geographic.geometry.map(measure.geometry_length) / 1000
    roads = roads.loc[roads.km_sonora.gt(0)].copy()
    agency = normalize(roads.ADMINISTRA)
    material = normalize(roads.RECUBRI)
    unexpected = set(material) - set(SURFACES) - {"", "N/a", "N/d"}
    if unexpected:
        raise ValueError(f"Unexpected surface labels: {unexpected}")
    roads["administracion"] = agency.map({
        "Federal": "Federal", "Estatal": "Estatal", "Municipal": "Municipal",
        "Otro": "Otro administrador", "Particular": "Otro administrador",
    }).fillna("Sin dato / N/A")
    roads["recubrimiento"] = material.where(material.isin(SURFACES), "Sin dato / N/A")
    return boundary, roads


def summary(roads, keys):
    return roads.groupby(keys, dropna=False).agg(
        tramos=("ID_RED", "nunique"), km=("km_sonora", "sum")
    ).reset_index()


def write_outputs(boundary, roads):
    output = ROOT / "data/processed"
    output.mkdir(parents=True, exist_ok=True)
    temp = output / "red-vial-sonora.tmp.gpkg"
    temp.unlink(missing_ok=True)
    roads.to_file(temp, layer="red_vial_sonora", index=False)
    boundary.to_crs(roads.crs).to_file(temp, layer="limite_sonora", index=False)
    temp.replace(output / "red-vial-sonora.gpkg")
    for name, keys in {
        "por_administracion": ["administracion"],
        "por_recubrimiento": ["recubrimiento"],
        "por_tipo_administracion_recubrimiento": ["TIPO_VIAL", "administracion", "recubrimiento"],
    }.items():
        summary(roads, keys).to_csv(output / f"{name}.csv", index=False, float_format="%.6f")
    print(summary(roads, ["TIPO_VIAL"]).to_string(index=False))
    print(summary(roads, ["administracion"]).to_string(index=False))
    print(summary(roads, ["recubrimiento"]).to_string(index=False))
    print(roads.groupby(["TIPO_VIAL", "CONDICION"]).size().to_string())
    print(roads.groupby(["TIPO_VIAL", "ADMINISTRA"]).size().to_string())


def render(boundary, roads):
    fig = plt.figure(figsize=(8, 10), dpi=135, facecolor=BG)
    t = fig.text
    t(.065, .951, "#30DAYMAPCHALLENGE 2026", color="#62ded4", fontsize=10, weight="bold")
    t(.935, .951, "02 / 30", color=INK, fontsize=11, weight="bold", ha="right")
    t(.065, .877, "Sonora más allá del asfalto", color=INK, fontsize=30, weight="bold")
    t(.068, .823, "LÍNEAS  /  Carreteras y caminos registrados en la RNC 2025",
      color=MUTED, fontsize=10.6)
    ax = fig.add_axes([.066, .299, .868, .494], facecolor="#172b3c")
    projected = roads.to_crs(MAP_CRS)
    region = boundary.to_crs(MAP_CRS)
    region.plot(ax=ax, facecolor="#253847", edgecolor="#697f8e", linewidth=.62)
    xmin, ymin, xmax, ymax = region.total_bounds
    ax.set_xlim(xmin - 150000, xmax + 150000)
    ax.set_ylim(ymin - 18000, ymax + 18000)
    ax.set_aspect("equal", adjustable="datalim")
    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_color("#435766")
    widths = {"Sin dato / N/A": .18, "Otro administrador": .35, "Municipal": .36,
              "Estatal": .58, "Federal": .82}
    for agency, color in reversed(ADMIN.items()):
        group = projected.loc[projected.administracion.eq(agency)]
        segments = [list(geom.coords) for geom in group.geometry.explode()]
        ax.add_collection(LineCollection(segments, colors=color, linewidths=widths[agency],
                                         alpha=.64 if agency == "Sin dato / N/A" else .89))
    ax.text(.94, .88, "N", transform=ax.transAxes, ha="center", color=INK, fontsize=8)
    ax.annotate("", xy=(.94, .86), xytext=(.94, .79), xycoords="axes fraction",
                arrowprops={"arrowstyle": "-|>", "color": INK, "lw": .8})
    ax.plot([xmin - 109000, xmin - 9000], [ymin + 35000]*2, color=INK, lw=1.2)
    ax.text(xmin - 59000, ymin + 15400, "100 km", color=INK, fontsize=7, ha="center")
    ax.text(-145000, -158000, "Golfo de\nCalifornia", color=MUTED, fontsize=9,
            rotation=-34, ha="center", fontstyle="italic")
    for data_x, name in ((.067, "ADMINISTRACIÓN"), (.535, "RECUBRIMIENTO")):
        t(data_x, .270, name, color=MUTED, fontsize=8.8, weight="bold")
    for x, end, key, palette in ((.067, .456, "administracion", ADMIN),
                                  (.535, .933, "recubrimiento", SURFACES)):
        totals = summary(roads, [key]).set_index(key).km
        maximum = max(totals.max(), 1)
        panel = fig.add_axes([x, .139, end - x, .108], facecolor="none")
        panel.set_xlim(0, 1); panel.set_ylim(-.4, 5.7); panel.axis("off")
        for i, (label, color) in enumerate(palette.items()):
            y = 5.45 - i
            value = totals.get(label, 0)
            panel.text(0, y, label, va="center", fontsize=7.6, color=INK)
            panel.barh(y, .27 * value / maximum, left=.44, height=.23, color=color)
            panel.text(1, y, f"{value:,.0f} km", va="center", ha="right",
                       fontsize=7.3, color=INK, family="DejaVu Sans Mono")
    kinds = summary(roads, ["TIPO_VIAL"]).set_index("TIPO_VIAL")
    rows = []
    for kind in ("Carretera", "Camino"):
        row = kinds.loc[kind]
        rows.append(f"{kind}s   {row.km:,.0f} km · {int(row.tramos):,} tramos")
    t(.067, .106, "    /    ".join(rows), color=INK, fontsize=8.7, weight="bold")
    t(.067, .075, "Longitud de los tramos dentro de Sonora. Quedan fuera calles, veredas y enlaces.",
      color=MUTED, fontsize=7.3)
    t(.067, .044, "Fuentes  INEGI, SICT e IMT · RNC 2025   /   INEGI · Marco Geoestadístico 2025",
      color=MUTED, fontsize=7.6)
    out = ROOT / "maps"
    out.mkdir(exist_ok=True)
    for extension in ("png", "svg", "pdf"):
        fig.savefig(out / f"sonora-day-02.{extension}", facecolor=BG)
    plt.close(fig)


def build(source):
    boundary, roads = load_roads(source)
    write_outputs(boundary, roads)
    render(boundary, roads)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--extracted", type=Path, help="Optional directory with extracted inputs")
    args = parser.parse_args()
    if args.extracted:
        build(args.extracted)
    else:
        with TemporaryDirectory() as directory:
            extract_sources(directory)
            build(Path(directory))
