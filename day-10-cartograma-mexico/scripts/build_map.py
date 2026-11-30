"""Generate the Day 10 geographic map and population cartogram."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle
import geopandas as gpd
import numpy as np
import pandas as pd
from shapely.geometry import Point

ROOT = Path(__file__).resolve().parents[1]
PAPER = "#f5f0e6"
INK = "#142d2d"
MUTED = "#4f6160"
COLORS = {"15": "#a83e37", "09": "#745085", "26": "#287d78", "08": "#a85d22"}
DEFAULT = "#b5c8bd"
ABBR = "AGS BC BCS CAM COAH COL CHIS CHIH CDMX DGO GTO GRO HGO JAL MÉX MICH MOR NAY NL OAX PUE QRO QROO SLP SIN SON TAB TAM TLAX VER YUC ZAC".split()


def separate(anchors, radii):
    positions = anchors.copy()
    gap = .018
    for step in range(950):
        if step < 450:
            positions += .025 * (anchors - positions)
        for i, j in zip(*np.triu_indices(len(radii), 1)):
            delta = positions[j] - positions[i]
            distance = np.linalg.norm(delta)
            overlap = radii[i] + radii[j] + gap - distance
            if overlap > 0:
                direction = delta / distance if distance else np.array([1., 0.])
                positions[i] -= direction * overlap / 2
                positions[j] += direction * overlap / 2
    return positions


def main():
    source = ROOT / "data/source"
    out = ROOT / "data/processed"
    maps = ROOT / "maps"
    out.mkdir(parents=True, exist_ok=True)
    maps.mkdir(exist_ok=True)
    table = pd.read_excel(source / "eic2025_vivienda.xlsx", sheet_name="02", header=None)
    totals = table.loc[table[1].eq("Total") & table[2].eq("Valor"), [0, 4]].copy()
    national = int(totals.iloc[0, 1])
    states = totals.iloc[1:].copy()
    states.columns = ["label", "poblacion"]
    states["CVE_ENT"] = states.label.str.extract(r"^(\d{2}) ")
    states["poblacion"] = states.poblacion.astype(int)
    assert national == states.poblacion.sum() == 130393389
    geo = gpd.read_file(source / "marco-2025-entidades.zip").to_crs(6933)
    geo = geo[["CVE_ENT", "NOMGEO", "geometry"]].merge(states.drop(columns="label"),
                                                    on="CVE_ENT", validate="one_to_one").sort_values("CVE_ENT")
    assert list(geo.CVE_ENT) == [f"{i:02}" for i in range(1, 33)]
    assert geo.geometry.is_valid.all()
    geo["poblacion_pct"] = geo.poblacion / national * 100
    geo["superficie_km2"] = geo.area / 1e6
    geo["superficie_pct"] = geo.superficie_km2 / geo.superficie_km2.sum() * 100
    geo["abreviatura"] = ABBR
    geo["color"] = geo.CVE_ENT.map(COLORS).fillna(DEFAULT)
    geo.to_file(out / "mexico-poblacion.gpkg", layer="entidades", driver="GPKG", mode="w")
    geo.drop(columns=["geometry", "color"]).to_csv(out / "poblacion-estatal.csv", index=False)

    # EPSG:6372 keeps a familiar regional orientation for circle placement.
    map_geo = geo.to_crs(6372)
    center = map_geo.geometry.representative_point()
    anchors = np.column_stack([center.x, center.y])
    anchors = (anchors - anchors.mean(axis=0)) / 950000
    radii = np.sqrt(geo.poblacion.to_numpy() / np.pi / 1e6) * .123
    positions = separate(anchors, radii)
    differences = positions[:, None, :] - positions[None, :, :]
    distances = np.linalg.norm(differences, axis=2)
    pairs = np.triu_indices(len(radii), 1)
    assert np.min((distances - radii[:, None] - radii[None, :])[pairs]) >= -1e-7
    layout = geo[["CVE_ENT", "NOMGEO", "poblacion", "abreviatura"]].copy()
    layout[["x", "y"]] = positions
    layout["radio"] = radii
    layout.to_csv(out / "cartograma-coordenadas.csv", index=False)

    fig = plt.figure(figsize=(8, 10), dpi=135, facecolor=PAPER)
    def text(x, y, value, size, color=INK, weight="normal", **kwargs):
        fig.text(x, y, value, fontsize=size, color=color, weight=weight, va="top", **kwargs)

    text(.06, .96, "30DAYMAPCHALLENGE 2026  /  DÍA 10  /  PROMPTING ONLY", 10, MUTED, "bold")
    text(.058, .91, "México a escala humana", 31, INK, "bold")
    text(.06, .842, "¿Cómo se vería el país si el tamaño de cada estado", 15)
    text(.06, .810, "dependiera de cuántas personas viven en él?", 15)

    for x, title, subtitle in [(.06, "México geográfico", "Las formas siguen los límites estatales"),
                                (.53, "México por población", "El área del círculo representa personas")]:
        text(x, .744, title, 15, INK, "bold")
        text(x, .711, subtitle, 8.5, MUTED)
    ax = fig.add_axes([.048, .345, .432, .346])
    ax.set_axis_off()
    simplified = map_geo.set_geometry(map_geo.geometry.simplify(600, preserve_topology=True))
    simplified.plot(ax=ax, color=geo.color.tolist(), edgecolor=PAPER, linewidth=.55)
    for _, state in simplified.loc[simplified.CVE_ENT.isin(COLORS)].iterrows():
        point = state.geometry.representative_point()
        if state.CVE_ENT in ("26", "08"):
            ax.text(point.x, point.y, state.abreviatura, ha="center", va="center",
                    color="white", fontsize=8, weight="bold")

    ax = fig.add_axes([.515, .345, .44, .346], aspect="equal")
    ax.set_axis_off()
    for row, (x, y), radius in zip(geo.itertuples(), positions, radii):
        ax.add_patch(Circle((x, y), radius, facecolor=row.color, edgecolor=PAPER, lw=.6))
        ax.text(x, y, row.abreviatura, va="center", ha="center", fontsize=5.7,
                color="white" if row.CVE_ENT in COLORS else INK, weight="bold")
    ax.set_xlim(min(positions[:, 0] - radii) - .04, max(positions[:, 0] + radii) + .04)
    ax.set_ylim(min(positions[:, 1] - radii) - .04, max(positions[:, 1] + radii) + .04)

    text(.06, .311, "CUATRO ENTIDADES, DOS FORMAS DE MEDIRLAS", 10, MUTED, "bold")
    text(.64, .276, "% del territorio", 9, MUTED, "bold", ha="right")
    text(.93, .276, "% de la población", 9, MUTED, "bold", ha="right")
    for i, code in enumerate(["15", "09", "08", "26"]):
        state = geo.loc[geo.CVE_ENT.eq(code)].iloc[0]
        y = .244 - .034 * i
        name = "Estado de México" if code == "15" else state.NOMGEO
        text(.06, y, name, 12, state.color, "bold")
        text(.64, y, f"{state.superficie_pct:.2f}%", 12, ha="right")
        text(.93, y, f"{state.poblacion_pct:.2f}%", 12, ha="right")

    text(.06, .071, "Población en viviendas particulares habitadas · Octubre de 2025", 8.7, MUTED)
    text(.06, .050, "Fuente: INEGI, Encuesta Intercensal 2025 y Marco Geoestadístico Integrado 2025.", 8.2, MUTED)
    fig.savefig(maps / "dia-10-mexico-a-escala-humana.png", dpi=135)
    fig.savefig(maps / "dia-10-mexico-a-escala-humana.svg")
    plt.close(fig)


if __name__ == "__main__":
    main()
