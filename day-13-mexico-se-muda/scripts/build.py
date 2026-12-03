"""Map interstate migration using INEGI's published 2025 estimates."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory
import json

import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm
from matplotlib.patches import FancyArrowPatch
import pandas as pd
from shapely.geometry import LineString

ROOT = Path(__file__).resolve().parents[1]
PAPER, INK, MUTED = "#f4f0e7", "#182c32", "#435a5e"
OUT, IN = "#b34a3f", "#177b72"
TOP = 8


def load():
    book = ROOT / "data/source/eic2025_migracion.xlsx"
    six = pd.read_excel(book, sheet_name="06", header=None)
    codes = six[0].str.match(r"^\d{2} ", na=False) & six[2].str.match(r"^\d{2} ", na=False)
    matrix = six.loc[codes & six[1].eq("En otra entidad"), [0, 2, 3, 4]].copy()
    matrix.columns = ["destino", "origen", "estimador", "valor"]
    for key in ("origen", "destino"):
        matrix[key] = matrix[key].str[:2]
    flows = matrix.pivot(index=["origen", "destino"], columns="estimador", values="valor").reset_index()
    flows = flows.rename(columns={"Valor": "personas", "Coeficiente de variación": "cv_pct",
                                  "Error estándar": "error_estandar",
                                  "Límite inferior de confianza": "ic90_inf",
                                  "Límite superior de confianza": "ic90_sup"})
    flows["personas"] = pd.to_numeric(flows.personas).astype(int)
    for field in ["cv_pct", "error_estandar", "ic90_inf", "ic90_sup"]:
        flows[field] = pd.to_numeric(flows[field], errors="coerce")
    twelve = pd.read_excel(book, sheet_name="12", header=None)
    nation = twelve.loc[twelve[0].eq("Estados Unidos Mexicanos") & twelve[1].eq("Total") & twelve[2].eq("Valor"), 4].item()
    selected = twelve.loc[twelve[0].str.match(r"^\d{2} ", na=False) & twelve[1].eq("Total"), [0, 2, 4, 5, 6]].copy()
    selected.columns = ["etiqueta", "estimador", "llegadas", "salidas", "saldo"]
    selected["CVE_ENT"] = selected.etiqueta.str[:2]
    stats = selected.loc[selected.estimador.eq("Valor")].drop(columns=["estimador", "etiqueta"])
    for col in ("llegadas", "salidas", "saldo"):
        stats[col] = stats[col].astype(int)
    bounds = selected.pivot(index="CVE_ENT", columns="estimador", values="saldo")
    stats = stats.join(bounds[["Límite inferior de confianza", "Límite superior de confianza"]]
                       .rename(columns={"Límite inferior de confianza": "saldo_ic90_inf",
                                        "Límite superior de confianza": "saldo_ic90_sup"}), on="CVE_ENT")
    assert len(flows) == 32 * 31 and flows.origen.ne(flows.destino).all()
    assert flows.personas.sum() == nation == stats.llegadas.sum() == stats.salidas.sum()
    check = stats.set_index("CVE_ENT").sort_index()
    assert check.llegadas.eq(flows.groupby("destino").personas.sum()).all()
    assert check.salidas.eq(flows.groupby("origen").personas.sum()).all()
    assert check.saldo.eq(check.llegadas - check.salidas).all() and check.saldo.sum() == 0
    states = gpd.read_file(ROOT / "data/source/marco-2025-entidades.zip").to_crs(6372)
    states = states[["CVE_ENT", "NOMGEO", "geometry"]].merge(stats, on="CVE_ENT", validate="one_to_one")
    assert len(states) == 32 and states.geometry.is_valid.all()
    names = states.set_index("CVE_ENT").NOMGEO.replace(
        {"México": "Estado de México", "Veracruz de Ignacio de la Llave": "Veracruz",
         "Michoacán de Ocampo": "Michoacán", "Coahuila de Zaragoza": "Coahuila"})
    for key in ("origen", "destino"):
        flows[f"{key}_nombre"] = flows[key].map(names)
    flows = flows.sort_values(["personas", "origen", "destino"], ascending=[False, True, True])
    flows.insert(0, "puesto", range(1, len(flows)+1))
    return states, flows, int(nation)


def draw(states, flows, total, anchors, focus):
    fig = plt.figure(figsize=(8, 10), dpi=135, facecolor=PAPER)

    def label(x, y, txt, size, color=INK, weight="normal", **kwargs):
        fig.text(x, y, txt, fontsize=size, color=color, weight=weight, va="top", **kwargs)

    label(.061, .96, "30DAYMAPCHALLENGE 2026   /   DÍA 13   /   INTERACCIONES", 10, IN, "bold")
    label(.055, .903, "México se muda", 46, INK, "bold")
    label(.061, .807, "Cambios de residencia entre entidades · Octubre 2020–octubre 2025", 11, MUTED)
    label(.061, .757, f"{total/1e6:.2f} millones", 21, IN, "bold")
    label(.407, .746, "de personas vivían en otra entidad cinco años antes.", 10, MUTED)

    ax = fig.add_axes([.045, .329, .91, .398])
    ax.set_axis_off()
    norm = TwoSlopeNorm(vmin=-160000, vcenter=0, vmax=160000)
    cmap = matplotlib.colors.LinearSegmentedColormap.from_list("saldo", ["#c36b5d", "#e7e1d2", "#62b5a4"])
    states.set_geometry(states.geometry.simplify(450, preserve_topology=True)).plot(
        ax=ax, column="saldo", cmap=cmap, norm=norm, linewidth=.48, edgecolor=PAPER)
    fig.colorbar(matplotlib.cm.ScalarMappable(norm=norm, cmap=cmap), cax=fig.add_axes([.065, .345, .245, .009]),
                 orientation="horizontal", ticks=[]).outline.set_visible(False)
    label(.065, .374, "SALDO MIGRATORIO", 8, MUTED, "bold")
    label(.065, .336, "Más salidas", 7.4, MUTED)
    label(.31, .336, "Más llegadas", 7.4, MUTED, ha="right")
    for row in flows.head(TOP).iloc[::-1].itertuples():
        p, q = anchors[row.origen], anchors[row.destino]
        lw = 1.1 + 4 * (row.personas / flows.personas.max())**.7
        patch = FancyArrowPatch((p.x, p.y), (q.x, q.y), connectionstyle="arc3,rad=.23",
                                arrowstyle="-|>", mutation_scale=7 + lw*1.3,
                                shrinkA=2, shrinkB=2, color="#263844", linewidth=lw, alpha=.83, zorder=5)
        ax.add_patch(patch)
    selected = states.loc[states.CVE_ENT.eq(focus)]
    state = selected.iloc[0]
    incoming = flows.loc[flows.destino.eq(focus)]
    outgoing = flows.loc[flows.origen.eq(focus)]
    name = incoming.destino_nombre.iloc[0]
    selected.boundary.plot(ax=ax, color=INK, linewidth=1.1, zorder=6)
    p = anchors[focus]
    ax.scatter(p.x, p.y, s=24, facecolors=PAPER, edgecolors=INK, linewidths=1.1, zorder=8)
    label(.62, .339, "Flechas · 8 flujos mayores", 8.2, MUTED, "bold")

    label(.061, .282, f"{name} y sus principales intercambios", 14, INK, "bold")
    label(.061, .248, f"{state.llegadas:,} llegadas  ·  {state.salidas:,} salidas  ·  saldo {state.saldo:+,}", 9.2, MUTED)
    cols = [(.061, "Principales orígenes", incoming, "origen_nombre", IN),
            (.53, "Principales destinos", outgoing, "destino_nombre", OUT)]
    for x, title, data, field, color in cols:
        label(x, .207, title, 10.5, color, "bold")
        for i, (_, row) in enumerate(data.head(3).iterrows()):
            y = .175 - .027*i
            label(x, y, row[field], 9.4)
            label(x+.386, y, f"{row.personas:,}", 9.4, color, ha="right")
    label(.061, .066, "Población de 5 años y más · Estimaciones de la Encuesta Intercensal 2025", 8, MUTED)
    label(.061, .044, "Fuentes: INEGI, tabulados de Migración 06 y 12 · Marco Geoestadístico 2025", 8, MUTED)
    out = ROOT / "maps"
    out.mkdir(exist_ok=True)
    stem = "dia-13-mexico-se-muda" if focus == "26" else f"dia-13-mexico-se-muda-{focus}"
    fig.savefig(out / f"{stem}.png", dpi=135)
    fig.savefig(out / f"{stem}.svg")
    vector = out / f"{stem}.svg"
    vector.write_text("\n".join(line.rstrip() for line in vector.read_text().splitlines()) + "\n")
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--estado", choices=[f"{i:02}" for i in range(1, 33)], default="26",
                        help="Clave INEGI de dos dígitos, por ejemplo 26 Sonora o 14 Jalisco.")
    args = parser.parse_args()
    states, flows, total = load()
    out = ROOT / "data/processed"
    out.mkdir(exist_ok=True)
    state_index = states.set_index("CVE_ENT")
    anchors = state_index.geometry.representative_point()
    links = gpd.GeoDataFrame(flows, geometry=[LineString([anchors[o], anchors[d]])
                             for o, d in zip(flows.origen, flows.destino)], crs=states.crs)
    links["visible_mapa"] = links.puesto.le(TOP)
    with TemporaryDirectory(dir=out) as temp:
        gpkg = Path(temp) / "mexico-se-muda.gpkg"
        states.to_file(gpkg, layer="saldo_estatal", driver="GPKG")
        links.to_file(gpkg, layer="flujos", driver="GPKG", mode="a")
        gpkg.replace(out / gpkg.name)
    links.drop(columns="geometry").to_csv(out / "flujos-interestatales.csv", index=False)
    states.drop(columns="geometry").to_csv(out / "saldo-estatal.csv", index=False)
    (out / "auditoria.json").write_text(json.dumps({"entidades":len(states), "pares_dirigidos":len(flows),
                                                   "total_validado":total, "flechas_cartel": TOP}, indent=2)+"\n")
    draw(states, flows, total, anchors, args.estado)


if __name__ == "__main__":
    main()
