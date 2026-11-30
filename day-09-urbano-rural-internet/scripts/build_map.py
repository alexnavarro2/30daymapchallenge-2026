"""Reproduce the Day 09 estimates, GIS layer and artwork."""
import argparse
import json
import math
from pathlib import Path
from zipfile import ZipFile

import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import BoundaryNorm, ListedColormap
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
CODES = [f"{i:02}" for i in range(1, 33)]
COLUMNS = ["CVE_ENT", "TAMLOC", "INTERNET", "FACTOR", "ESTRATO", "UPM", "COBERTURA"]
BG = "#101d27"
INK = "#f7f2df"
MUTED = "#adc1ca"
ACCENT = "#f4bd73"


def read_clusters(archive, code):
    with ZipFile(archive) as zipped, zipped.open(f"viviendas{code}.csv") as source:
        data = pd.read_csv(source, usecols=COLUMNS, dtype={"CVE_ENT": str,
                           "ESTRATO": str, "UPM": str})
    if set(data.CVE_ENT) != {code} or not data.FACTOR.gt(0).all():
        raise ValueError(f"Entidad o factor inesperado en {archive}")
    data = data.dropna(subset=["INTERNET"]).copy()
    if not data.TAMLOC.isin(range(1, 6)).all() or not data.INTERNET.isin([7, 8, 9]).all():
        raise ValueError(f"Códigos de vivienda inesperados en {archive}")
    data["internet"] = data.FACTOR.where(data.INTERNET.eq(7), 0)
    data["sin_respuesta"] = data.FACTOR.where(data.INTERNET.eq(9), 0)
    data["n"] = 1
    return data.groupby(["CVE_ENT", "ESTRATO", "UPM", "COBERTURA", "TAMLOC"],
                        dropna=False)[["FACTOR", "internet", "sin_respuesta", "n"]].sum().reset_index()


def check_official(clusters, book):
    checks = []
    for sheet, key in [("41", "TAMLOC"), ("42", "CVE_ENT")]:
        table = pd.read_excel(book, sheet_name=sheet, header=None)
        values = table.loc[table[1].eq("Internet") & table[2].eq("Valor"), [0, 3, 4, 6]]
        expected_keys = [0, *range(1, 6)] if sheet == "41" else ["00", *CODES]
        if len(values) != len(expected_keys):
            raise ValueError(f"Estructura inesperada en la hoja {sheet}")
        for (label, total, rate, unknown), code in zip(values.itertuples(index=False, name=None), expected_keys):
            sample = clusters if code in (0, "00") else clusters.loc[clusters[key].eq(code)]
            totals = sample[["FACTOR", "internet", "sin_respuesta"]].sum()
            if totals.FACTOR != total or abs(100 * totals.internet / total - rate) > 0.000002 or abs(100 * totals.sin_respuesta / total - unknown) > 0.000002:
                raise ValueError(f"Los microdatos no reproducen la hoja {sheet}: {label} {totals.to_dict()} vs {(total, rate, unknown)}")
            checks.append({"hoja": sheet, "grupo": str(label), "viviendas": int(total),
                           "pct_internet_inegi": float(rate),
                           "pct_internet_calculado": float(100 * totals.internet / total)})
    return checks


def estimate(sample):
    urban = sample.TAMLOC.ge(2)
    result = {}
    influence = pd.Series(0.0, index=sample.index)
    for label, domain, sign in [("rural", ~urban, -1), ("urbano", urban, 1)]:
        totals = sample.loc[domain, ["FACTOR", "internet", "sin_respuesta", "n"]].sum()
        denominator = int(totals.FACTOR)
        rate = totals.internet / denominator if denominator else float("nan")
        result.update({f"viviendas_{label}": denominator, f"con_internet_{label}": int(totals.internet),
                       f"sin_respuesta_{label}": int(totals.sin_respuesta),
                       f"muestra_{label}": int(totals.n), f"pct_{label}": rate * 100})
        if denominator:
            influence.loc[domain] = sign * 100 * (sample.loc[domain, "internet"] -
                                                 rate * sample.loc[domain, "FACTOR"]) / denominator

    # Taylor linearization for the difference, retaining both domains in each PSU.
    # Coverage 1 is enumerated. Use the with-replacement variance approximation
    # for sampled PSUs and expose singleton strata for review.
    sampled = sample.COBERTURA.isin([2, 3])
    psus = (sample.loc[sampled, ["CVE_ENT", "ESTRATO", "UPM"]]
            .assign(influence=influence.loc[sampled])
            .groupby(["CVE_ENT", "ESTRATO", "UPM"], dropna=False).influence.sum())
    strata = psus.groupby(level=[0, 1]).agg(["size", "var"])
    gap = result["pct_urbano"] - result["pct_rural"]
    se = math.sqrt((strata["size"] * strata["var"]).sum()) if math.isfinite(gap) else float("nan")
    singleton = strata["size"].eq(1)
    result.update(brecha_pp=gap, error_estandar_aprox_pp=se,
                  ic90_inf_pp=gap - 1.645 * se, ic90_sup_pp=gap + 1.645 * se,
                  estratos_muestrales_una_upm=int(singleton.sum()))
    return result


def render(layer, national):
    colors = ["#70bfbd", "#b7d9be", "#e9d996", "#eeb06c", "#dc7954"]
    bounds = [0, 10, 20, 30, 40, 100.01]
    cmap = ListedColormap(colors)
    norm = BoundaryNorm(bounds, cmap.N)
    fig = plt.figure(figsize=(8, 10), dpi=135, facecolor=BG)

    def label(x, y, value, size, color=INK, weight="normal"):
        fig.text(x, y, value, fontsize=size, color=color, weight=weight, va="top")

    label(.065, .96, "30DAYMAPCHALLENGE 2026   /   DÍA 09   /   URBANO–RURAL", 11, ACCENT, "bold")
    label(.061, .907, "La brecha de internet", 36, INK, "bold")
    label(.063, .845, "estado por estado", 32, INK, "bold")
    label(.065, .774, "Diferencia en el porcentaje de viviendas con internet", 14, MUTED)
    label(.065, .745, "entre localidades urbanas y rurales de México, 2025", 14, MUTED)

    ax = fig.add_axes([.035, .26, .93, .465])
    ax.set_axis_off()
    layer = layer.set_geometry(layer.geometry.simplify(350, preserve_topology=True))
    layer.plot(ax=ax, column="brecha_pp", cmap=cmap, norm=norm, linewidth=.55,
               edgecolor=BG, missing_kwds={"color": "#85949b", "hatch": "///", "edgecolor": BG})
    ranked = layer.dropna(subset=["brecha_pp"]).sort_values(["brecha_pp", "CVE_ENT"])
    label_positions = {
        "26": (.38, .95, "left"),
        "19": (.61, .79, "left"),
        "01": (.30, .33, "right"),
        "29": (.75, .49, "left"),
    }
    extremes = pd.concat([ranked.head(2), ranked.tail(2)]).drop_duplicates("CVE_ENT")
    for state in extremes.itertuples():
        point = state.geometry.representative_point()
        x, y, align = label_positions.get(state.CVE_ENT, (.75, .60, "left"))
        layer.loc[layer.CVE_ENT.eq(state.CVE_ENT)].boundary.plot(ax=ax, linewidth=1.2, color=INK)
        ax.annotate(f"{state.NOMGEO} · {state.brecha_pp:.1f} pp", xy=(point.x, point.y),
                    xytext=(x, y), textcoords="axes fraction", ha=align, va="center",
                    fontsize=10, color=INK,
                    arrowprops={"arrowstyle": "-", "color": INK, "lw": .8})

    label(.065, .254, "BRECHA URBANA − RURAL · PUNTOS PORCENTUALES", 10, MUTED, "bold")
    for i, color in enumerate(colors):
        x = .065 + i * .127
        fig.add_artist(plt.Rectangle((x, .215), .124, .017, color=color, transform=fig.transFigure))
        label(x, .208, ["Menos de 10", "10 a <20", "20 a <30", "30 a <40", "40 o más"][i], 9)
    if layer.brecha_pp.isna().any():
        label(.72, .228, "▧  Sin estimación\n     comparable", 9, MUTED)

    for x, value, caption in [(.065, national["pct_rural"], "Rural · menos de 2 500"),
                              (.37, national["pct_urbano"], "Urbano · 2 500 o más"),
                              (.68, national["brecha_pp"], "Brecha nacional")]:
        label(x, .158, f"{value:.1f}" + (" pp" if x > .6 else "%"), 25, ACCENT, "bold")
        label(x, .115, caption, 10, MUTED)

    label(.065, .065, "Fuente: INEGI, Encuesta Intercensal 2025 y Marco Geoestadístico 2025.", 9, MUTED)
    label(.065, .045, "Viviendas particulares habitadas · Estimaciones ponderadas · Elaboración propia", 8.5, MUTED)
    fig.savefig(ROOT / "maps/dia-09-brecha-internet.png", dpi=135)
    fig.savefig(ROOT / "maps/dia-09-brecha-internet.svg")
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--microdatos", type=Path, required=True, help="Directorio con los ZIP estatales 01.zip a 32.zip")
    args = parser.parse_args()
    source = ROOT / "data/source"
    processed = ROOT / "data/processed"
    for directory in (processed, ROOT / "maps"):
        directory.mkdir(parents=True, exist_ok=True)
    clusters = pd.concat([read_clusters(args.microdatos / f"{code}.zip", code)
                          for code in CODES], ignore_index=True)
    checks = check_official(clusters, source / "eic2025_vivienda.xlsx")
    estimates = pd.DataFrame([{"CVE_ENT": code, **estimate(data)}
                              for code, data in clusters.groupby("CVE_ENT")])
    national = estimate(clusters)
    geo = gpd.read_file(source / "marco-2025-entidades.zip").to_crs(6372)
    layer = geo[["CVE_ENT", "NOMGEO", "geometry"]].merge(estimates, on="CVE_ENT", validate="one_to_one")
    if set(layer.CVE_ENT) != set(CODES) or not layer.geometry.is_valid.all():
        raise ValueError("Verificar cobertura o geometrías de la capa estatal")
    layer.drop(columns="geometry").sort_values("CVE_ENT").to_csv(processed / "brecha-estatal.csv", index=False)
    layer.to_file(processed / "brecha-estatal.gpkg", layer="brecha_estatal", driver="GPKG")
    web = layer.to_crs(4326)
    web = web.set_geometry(web.geometry.simplify(0.001, preserve_topology=True))
    web.to_file(processed / "brecha-estatal.geojson", driver="GeoJSON")
    audit = {"comprobaciones_tabulados": len(checks), "entidades": len(layer),
             "entidades_con_brecha": int(layer.brecha_pp.notna().sum()),
             "casos_control": checks, "nacional": national}
    (processed / "audit.json").write_text(json.dumps(audit, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
    render(layer, national)


if __name__ == "__main__":
    main()
