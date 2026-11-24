"""Audit the supplied LOCREPDA snapshot and reproduce Day 01."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import unicodedata

import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patheffects as effects
from shapely.geometry import Point, box

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data/source"
PROCESSED = ROOT / "data/processed"
MAPS = ROOT / "maps"
CRS = "+proj=aeqd +lat_0=29.7 +lon_0=-111 +datum=WGS84 +units=m +no_defs"
GROUPS = {
    "PUBLICO URBANO": ("Público urbano", "#55e5dd"),
    "AGRICOLA": ("Agrícola", "#ffbd73"),
    "PECUARIO": ("Pecuario", "#c5a7ff"),
    "OTROS": ("Otros usos", "#f0eee6"),
}
BG = "#101e2c"
INK = "#f6f2e8"
MUTED = "#a8bfcc"


def normalize(value):
    value = unicodedata.normalize("NFKD", str(value or "").strip().upper())
    return "".join(char for char in value if not unicodedata.combining(char))


def load_data():
    source = SOURCE / "LOCREPDA_HAR.gpkg"
    with sqlite3.connect(source.as_uri() + "?mode=ro", uri=True) as db:
        if db.execute("PRAGMA quick_check").fetchone() != ("ok",):
            raise ValueError("GeoPackage integrity check failed")
    captured = gpd.read_file(source, layer="subterraneos_captura")
    points = gpd.read_file(source, layer="subterraneos_sonora")
    if captured.crs.to_epsg() != 4326 or points.crs.to_epsg() != 4326:
        raise ValueError("Unexpected source CRS")
    if captured.FID.duplicated().any() or points.FID.duplicated().any():
        raise ValueError("Repeated source FID")
    expected = captured.loc[captured.ID_EDO.eq(26)].set_index("FID").sort_index()
    if not points.set_index("FID").sort_index().equals(expected):
        raise ValueError("Sonora layer differs from administrative subset")
    if (points.geometry.isna().any() or points.geometry.is_empty.any()
            or not points.geom_type.eq("Point").all()
            or not points.geometry.x.between(-180, 180).all()
            or not points.geometry.y.between(-90, 90).all()):
        raise ValueError("Invalid source point geometry")
    context = gpd.read_file("zip://" + str(SOURCE / "natural-earth-admin1.zip"))
    context = context.loc[context.adm0_a3.isin(["MEX", "USA"]),
                          ["adm0_a3", "name", "iso_3166_2", "geometry"]].copy()
    context.geometry = context.geometry.make_valid()
    sonora = context.loc[context.iso_3166_2.eq("MX-SON")].copy()
    if len(sonora) != 1:
        raise ValueError("Sonora boundary missing or ambiguous")
    context = context.clip(box(-119, 23, -104, 36), keep_geom_type=True)
    points["uso_mapa"] = points.USO.map(normalize).map(lambda u: u if u in GROUPS else "OTROS")
    points["dentro_ne"] = points.geometry.covered_by(sonora.geometry.iloc[0])
    return captured, points, sonora, context


def export_data(captured, points, sonora, context):
    PROCESSED.mkdir(parents=True, exist_ok=True)
    bundle = PROCESSED / "sonora.gpkg"
    layers = {"aprovechamientos_sonora": points, "limite_sonora": sonora,
              "limites_contexto": context}
    # Rebuild the complete package on each run and replace after all layers write.
    temporary = PROCESSED / "sonora.tmp.gpkg"
    temporary.unlink(missing_ok=True)
    for layer, frame in layers.items():
        frame.to_file(temporary, layer=layer, driver="GPKG", index=False, layer_options={"FID": "gpkg_pk"})
        frame.to_file(PROCESSED / f"{layer}.geojson", driver="GeoJSON", index=False)
    temporary.replace(bundle)
    har = json.loads((SOURCE / "validacion.json").read_text())
    lots = [lot["filas"] for lot in har["lotes"] if "filas" in lot]
    summary = {
        "source_sha256": sha256((SOURCE / "LOCREPDA_HAR.gpkg").read_bytes()).hexdigest(),
        "source_crs": "EPSG:4326",
        "captured_records": len(captured), "sonora_records": len(points),
        "distinct_sonora_coordinates": len(set(zip(points.geometry.x, points.geometry.y))),
        "sonora_municipality_codes": int(points.CVEMPIO.nunique()),
        "sonora_bounds_wgs84": points.total_bounds.tolist(),
        "covered_by_natural_earth_sonora": int(points.dentro_ne.sum()),
        "outside_natural_earth_sonora": int((~points.dentro_ne).sum()),
        "raw_use_counts": dict(Counter(points.USO.fillna("").str.strip())),
        "mapped_use_counts": dict(Counter(points.uso_mapa)),
        "har_row_sum_in_distinct_bodies": sum(lots),
        "har_bodies_of_2500_rows": lots.count(2500),
        "nominal_snapshot": har["corte_nominal"],
        "capture_first_request_utc": min(lot["inicio"] for lot in har["lotes"]),
        "capture_last_request_utc": max(lot["inicio"] for lot in har["lotes"]),
    }
    (PROCESSED / "audit.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n")
    return summary


def render(points, sonora, context, audit):
    MAPS.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"svg.fonttype": "path", "pdf.fonttype": 42,
                         "font.family": "DejaVu Sans"})
    fig = plt.figure(figsize=(8, 10), dpi=135, facecolor=BG)
    t = fig.text
    t(.065, .950, "#30DAYMAPCHALLENGE 2026", color="#55e5dd",
      fontsize=10, weight="bold")
    t(.935, .950, "01 / 30", ha="right", color=INK, fontsize=11, weight="bold")
    t(.065, .881, "El mapa invisible", color=INK, fontsize=38, weight="bold")
    t(.065, .825, "del agua en Sonora", color=INK, fontsize=38, weight="bold")
    t(.068, .780, "PUNTOS  /  Aprovechamientos subterráneos · Enero de 2021",
      color=MUTED, fontsize=11)
    ax = fig.add_axes([.065, .257, .87, .488], facecolor="#132c40")
    projected = points.to_crs(CRS)
    region = sonora.to_crs(CRS)
    context.to_crs(CRS).plot(ax=ax, color="#223443", edgecolor="#516471", linewidth=.5)
    region.plot(ax=ax, color="#334754", edgecolor="#a2b6bf", linewidth=.8)
    for key in ("OTROS", "PECUARIO", "AGRICOLA", "PUBLICO URBANO"):
        part = projected.loc[projected.uso_mapa.eq(key)]
        ax.scatter(part.geometry.x, part.geometry.y, s=2.9, c=GROUPS[key][1],
                   linewidths=0, alpha=.77, zorder=4)
    ax.set(xlim=(-531000, 525000), ylim=(-409000, 335000), aspect="equal")
    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_color("#516471")

    def label(lon, lat, text, **kwargs):
        p = gpd.GeoSeries([Point(lon, lat)], crs=4326).to_crs(CRS).iloc[0]
        ax.text(p.x, p.y, text, color="#a8bfcc", fontsize=8, ha="center",
                zorder=6, **kwargs)

    label(-112.35, 32.08, "ESTADOS UNIDOS")
    label(-111.38, 27.45, "Golfo de California", fontstyle="italic", rotation=-28)
    label(-108.12, 30.12, "CHIHUAHUA", rotation=90)
    label(-114.60, 28.95, "BAJA\nCALIFORNIA")
    label(-108.38, 27.10, "SINALOA")
    ax.text(-17000, -24000, "S O N O R A", color=INK, fontsize=11, weight="bold",
            zorder=6, path_effects=[effects.withStroke(linewidth=3, foreground="#334754")])
    ax.text(433000, 272000, "N", ha="center", color=INK, fontsize=9)
    ax.annotate("", xy=(433000, 261000), xytext=(433000, 208000),
                arrowprops={"arrowstyle": "-|>", "color": INK})
    ax.plot([-485000, -385000], [-352000, -352000], c=INK, lw=1.5)
    ax.vlines([-485000, -385000], -357000, -347000, color=INK, lw=1)
    ax.text(-435000, -373000, "100 km", color=INK, ha="center", fontsize=8)
    total = audit["sonora_records"]
    t(.065, .195, f"{total:,}", color=INK, fontsize=34, weight="bold")
    t(.068, .166, "registros capturados", color=MUTED, fontsize=10)
    t(.404, .223, "USO PRINCIPAL REGISTRADO (USO)", color=MUTED, fontsize=8.4, weight="bold")
    for i, (key, (label_text, color)) in enumerate(GROUPS.items()):
        y = .194 - .024 * i
        count = audit["mapped_use_counts"].get(key, 0)
        t(.405, y, "●", color=color, fontsize=9)
        t(.431, y, label_text, color=INK, fontsize=9)
        t(.934, y, f"{count:,}    {count / total:5.1%}", ha="right",
          color=INK, fontsize=8.8, family="DejaVu Sans Mono")
    t(.068, .094, "Un símbolo por registro. Hay puntos superpuestos. Cobertura estatal sin verificar.",
      color=MUTED, fontsize=8.3)
    t(.068, .056, "Fuente  CONAGUA · LOCREPDA / REPDA · Captura del 20 nov 2026",
      color=INK, fontsize=8.2)
    t(.068, .035, "sigagis.conagua.gob.mx/locrepda20/   •   Límites  Natural Earth 1:10 M",
      color=MUTED, fontsize=8.2)
    for extension in ("png", "svg", "pdf"):
        fig.savefig(MAPS / f"sonora-day-01.{extension}", facecolor=BG)
    plt.close(fig)


if __name__ == "__main__":
    captured, points, sonora, context = load_data()
    report = export_data(captured, points, sonora, context)
    render(points, sonora, context, report)
    print(json.dumps(report, ensure_ascii=False, indent=2))
