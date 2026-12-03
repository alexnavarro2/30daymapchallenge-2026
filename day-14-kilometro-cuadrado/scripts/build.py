"""Draw four equal-area kilometre squares from a saved OpenStreetMap snapshot."""
import argparse
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree

import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pyproj import CRS, Transformer
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import split, transform

ROOT = Path(__file__).resolve().parents[1]
SITES = [
    ("hermosillo", "Hermosillo", "Sonora", 29.076, -110.960),
    ("cdmx", "Ciudad de México", "Centro Histórico", 19.4326, -99.1332),
    ("cuetzalan", "Cuetzalan", "Sierra Norte de Puebla", 20.017, -97.522),
    ("celestun", "Celestún", "Costa de Yucatán", 20.859, -90.4025),
]
PAPER, INK, MUTED = "#f8f2e6", "#202c2b", "#4e615b"
LAND, FOOT, ROAD, PATH, PARK, WATER = "#efe8d8", "#a04632", "#475753", "#88938b", "#c5d4b2", "#a9ced2"
SQUARE = box(-500, -500, 500, 500)


def read_panel(key, lat, lon, source=None):
    local = CRS.from_proj4(f"+proj=laea +lat_0={lat} +lon_0={lon} +datum=WGS84 +units=m +no_defs")
    to_local = Transformer.from_crs(4326, local, always_xy=True)
    east, north = to_local.transform(lon, lat)
    assert abs(east) < 1e-6 and abs(north) < 1e-6 and SQUARE.area == 1_000_000
    source = source or ROOT / "data/source" / f"{key}.osm"
    root = ElementTree.parse(source).getroot()
    assert root.tag == "osm"
    bounds = root.find("bounds")
    inverse = Transformer.from_crs(local, 4326, always_xy=True)
    for x, y in SQUARE.exterior.coords:
        a, b = inverse.transform(x, y)
        assert float(bounds.attrib["minlon"]) <= a <= float(bounds.attrib["maxlon"])
        assert float(bounds.attrib["minlat"]) <= b <= float(bounds.attrib["maxlat"])
    nodes = {n.attrib["id"]: (float(n.attrib["lon"]), float(n.attrib["lat"])) for n in root.findall("node")}
    elements = []
    for way in root.findall("way"):
        tags = {tag.attrib["k"]: tag.attrib["v"] for tag in way.findall("tag")}
        h = tags.get("highway", "")
        natural = tags.get("natural")
        if tags.get("building", "no") != "no":
            kind = "edificio"
        elif h and h not in {"construction", "proposed", "abandoned", "raceway"} and tags.get("area") != "yes":
            kind = "sendero" if h in {"footway", "steps", "path", "cycleway", "pedestrian", "bridleway"} else "calle"
        elif natural in {"water", "coastline"}:
            kind = "agua" if natural == "water" else "costa"
        elif tags.get("leisure") in {"park", "garden", "nature_reserve"}:
            kind = "parque"
        else:
            continue
        refs = [n.attrib["ref"] for n in way.findall("nd")]
        if len(refs) < 2 or any(n not in nodes for n in refs):
            continue
        coords = [to_local.transform(*nodes[n]) for n in refs]
        area = kind in {"edificio", "parque", "agua"}
        if area and (len(refs) < 4 or refs[0] != refs[-1]):
            continue
        geom = Polygon(coords).buffer(0) if area else LineString(coords)
        if kind == "costa" and key == "celestun":
            pieces = split(SQUARE, geom)
            west = Point(-499.9, 0)
            sea = [piece for piece in pieces.geoms if piece.covers(west)]
            if len(pieces.geoms) > 1 and len(sea) == 1:
                elements.append({"sitio": key, "capa": "agua", "osm_way": way.attrib["id"],
                                 "tipo_osm": "mar derivado de costa", "geometry": sea[0]})
        clipped = geom.intersection(SQUARE)
        if (area and clipped.area > 0) or (not area and clipped.length > 0):
            elements.append({"sitio": key, "capa": kind, "osm_way": way.attrib["id"],
                             "tipo_osm": h if kind in {"calle", "sendero"} else tags.get("building", kind),
                             "geometry": clipped})
    if not elements:
        raise ValueError(f"El extracto {key} no contiene elementos cartografiables dentro del recuadro.")
    return gpd.GeoDataFrame(elements, crs=local), local


def draw(panels, sites, output):
    fig = plt.figure(figsize=(8, 10), dpi=135, facecolor=PAPER)
    def text(x, y, s, size, color=INK, weight="normal"):
        return fig.text(x, y, s, va="top", fontsize=size, color=color, weight=weight)
    text(.057, .967, "30DAYMAPCHALLENGE 2026   /   DÍA 14   /   MAPA BORGEANO", 10, FOOT, "bold")
    text(.054, .922, "Un kilómetro cuadrado,", 30, INK, "bold")
    text(.054, .876, "cuatro Méxicos", 30, INK, "bold")
    text(.057, .817, "Cuatro recuadros a la misma escala, con el mismo norte y la misma leyenda.", 10, MUTED)
    for i, ((key, title, subtitle, _, _), (data, _)) in enumerate(zip(sites, panels)):
        x = .057 + (i % 2) * .455
        top = .775 - (i // 2) * .344
        text(x, top, title, 14, INK, "bold")
        text(x, top-.026, subtitle, 8, MUTED)
        ax = fig.add_axes([x, top-.326, .35125, .281], aspect="equal")
        ax.set_facecolor(LAND)
        for kind, color, width in [
            ("agua", WATER, None), ("parque", PARK, None), ("sendero", PATH, .48),
            ("calle", ROAD, .78), ("edificio", FOOT, None), ("costa", "#5c939c", .6),
        ]:
            subset = data.loc[data.capa.eq(kind)]
            if len(subset):
                subset.plot(ax=ax, color=color, linewidth=0 if width is None else width)
        ax.set_xlim(-500, 500)
        ax.set_ylim(-500, 500)
        ax.set_xlabel("")
        ax.set_ylabel("")
        ax.set_xticks([])
        ax.set_yticks([])
        for spine in ax.spines.values():
            spine.set_color("#889387")
            spine.set_linewidth(.5)
        ax.add_patch(plt.Rectangle((-485, -480), 290, 102, facecolor=PAPER, edgecolor="none", zorder=8))
        ax.plot([-470,-220], [-450,-450], color=INK, lw=1.5, zorder=9)
        ax.text(-470,-418, "250 m", fontsize=6.5, color=INK, zorder=9)
    for x, label, color in [(.057,"Calles",ROAD),(.215,"Senderos",PATH),(.405,"Edificios",FOOT),
                             (.586,"Parques",PARK),(.758,"Agua",WATER)]:
        text(x,.071,"■",10,color)
        text(x+.021,.071,label,8,MUTED)
    text(.057,.046,"Cada recuadro mide 1,000 × 1,000 m · La cobertura de edificios varía entre sitios.",8,MUTED)
    text(.057,.025,"© Colaboradores de OpenStreetMap · ODbL · openstreetmap.org/copyright",8,MUTED)
    fig.savefig(output / "dia-14-cuatro-mexicos.png", dpi=135)
    svg = output / "dia-14-cuatro-mexicos.svg"
    fig.savefig(svg)
    svg.write_text("\n".join(line.rstrip() for line in svg.read_text().splitlines()) + "\n")
    plt.close(fig)


def download(locality, lat, lon, destination):
    if not -85 < lat < 85 or not -179.9 < lon < 179.9:
        raise ValueError("Usa latitud entre −85 y 85 y longitud entre −179.9 y 179.9.")
    local = CRS.from_proj4(f"+proj=laea +lat_0={lat} +lon_0={lon} +datum=WGS84 +units=m +no_defs")
    to_wgs = Transformer.from_crs(local, 4326, always_xy=True)
    corners = [to_wgs.transform(x, y) for x, y in box(-650,-650,650,650).exterior.coords]
    x, y = zip(*corners)
    bbox = f"{min(x):.8f},{min(y):.8f},{max(x):.8f},{max(y):.8f}"
    with TemporaryDirectory(dir=destination.parent) as temp:
        staged = Path(temp) / "extracto.osm"
        subprocess.run(["curl", "--fail", "--silent", "--show-error", "--max-time", "75",
                        f"https://api.openstreetmap.org/api/0.6/map?bbox={bbox}",
                        "--output", str(staged)], check=True)
        if ElementTree.parse(staged).getroot().tag != "osm":
            raise ValueError(f"OpenStreetMap devolvió un extracto inválido para {locality}.")
        staged.replace(destination)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--localidad", nargs=3, metavar=("NOMBRE","LAT","LON"),
                        help="Reemplaza Celestún por un recuadro centrado en latitud y longitud WGS 84.")
    parser.add_argument("--osm", type=Path, help="Extracto XML de OpenStreetMap opcional para la localidad.")
    parser.add_argument("--salida", type=Path, default=Path("personalizado"))
    args = parser.parse_args()
    sites = SITES.copy()
    source = None
    base = ROOT
    if args.localidad:
        name, lat, lon = args.localidad
        lat, lon = float(lat), float(lon)
        sites[-1] = ("localidad", name, f"{lat:.4f}, {lon:.4f}", lat, lon)
        base = args.salida.resolve()
        base.mkdir(parents=True, exist_ok=True)
        source = args.osm or base / "localidad.osm"
        if args.osm is None:
            download(name, lat, lon, source)
    elif args.osm:
        parser.error("--osm requiere --localidad")
    output = base / "data/processed"
    output.mkdir(parents=True, exist_ok=True)
    maps = base / "maps"
    maps.mkdir(parents=True, exist_ok=True)
    panels = [read_panel(k, lat, lon, source if k == "localidad" else None)
              for k, _, _, lat, lon in sites]
    with TemporaryDirectory(dir=output) as temp:
        file = Path(temp) / "cuatro-mexicos.gpkg"
        for (key, _, _, _, _), (frame, crs) in zip(sites, panels):
            square = gpd.GeoDataFrame({"sitio": [key], "area_m2": [1_000_000]}, geometry=[SQUARE], crs=crs)
            square.to_file(file, layer=f"{key}_recuadro")
            for name, kinds in [("lineas", {"calle","sendero","costa"}), ("areas", {"edificio","parque","agua"})]:
                subset = frame.loc[frame.capa.isin(kinds)]
                if len(subset):
                    subset.to_file(file, layer=f"{key}_{name}")
            print(key, frame.capa.value_counts().to_dict(), flush=True)
        file.replace(output / file.name)
    draw(panels, sites, maps)


if __name__ == "__main__":
    main()
