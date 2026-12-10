"""Build the Day 21 regional comparison from archived public responses."""
from pathlib import Path
import json

import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import BoundaryNorm, ListedColormap
from matplotlib.patches import Rectangle
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data/source"
NAMES = dict(ARG="Argentina", BOL="Bolivia", BRA="Brasil", CHL="Chile",
             COL="Colombia", CRI="Costa Rica", CUB="Cuba", DOM="Rep. Dominicana",
             ECU="Ecuador", SLV="El Salvador", GTM="Guatemala", HTI="Haití",
             HND="Honduras", MEX="México", NIC="Nicaragua", PAN="Panamá",
             PRY="Paraguay", PER="Perú", URY="Uruguay", VEN="Venezuela")
START, END = "2026-11-30T00:00:00Z", "2026-12-10T00:00:00Z"
PAPER, INK, MUTED, MEXICO = "#f7f2e9", "#20302b", "#535f56", "#a53c2c"


def read(name):
    return json.loads((SOURCE / name).read_text())


def contributors(response):
    records = response["result"]["topics"]["contributor"]
    assert len({item["country"] for item in records}) == len(records)
    assert all(item["value"] >= 0 and int(item["value"]) == item["value"] for item in records)
    return {item["country"]: int(item["value"]) for item in records}


def ranking():
    response = read("osm-10dias.json")
    assert response["query"]["timespan"] == dict(startDate=START, endDate=END)
    assert read("osm-metadata.json")["result"]["max_timestamp"] >= END
    latest = read("osm-ultimo-dia.json")
    assert latest["query"]["timespan"] == dict(startDate="2026-12-09T00:00:00Z", endDate=END)
    full = contributors(response)
    assert len(contributors(latest)) > 20
    assert all(full[code] >= count for code, count in contributors(latest).items())
    records = read("world-bank-2025.json")[1]
    assert all(r["date"] == "2025" and r["indicator"]["id"] == "SP.POP.TOTL" for r in records)
    pop = {r["countryiso3code"]: r["value"] for r in records}
    assert set(pop) == set(NAMES) and set(NAMES) <= set(full)
    assert all(isinstance(value, int) and value > 0 for value in pop.values())
    table = pd.DataFrame({"iso3": list(NAMES), "pais": list(NAMES.values())})
    table["colaboradores"] = table.iso3.map(full)
    table["poblacion_2025"] = table.iso3.map(pop)
    table["por_millon"] = table.colaboradores * 1_000_000 / table.poblacion_2025
    for metric, rank in [("colaboradores","puesto_total"), ("por_millon","puesto_por_millon")]:
        table[rank] = table[metric].rank(method="min",ascending=False).astype(int)
    return table.sort_values(["puesto_total", "iso3"])


def decimal(value):
    return f"{value:.2f}".replace(".", ",")


def render(world, countries, table):
    fig = plt.figure(figsize=(8,10), dpi=135, facecolor=PAPER)
    plt.rcParams["svg.fonttype"] = "none"

    def label(x,y,value,size,color=INK,weight="normal"):
        fig.text(x,y,value,fontsize=size,color=color,weight=weight,va="top")

    mex = table.set_index("iso3").loc["MEX"]
    label(.060,.954,"#30DAYMAPCHALLENGE 2026   /   DÍA 21   /   OPENSTREETMAP",9,MUTED,"bold")
    label(.055,.907,"¿Quién está dibujando",35,INK,"bold")
    label(.055,.851,"América Latina?",35,INK,"bold")
    label(.060,.776,"Cuentas activas en 20 países · 30 nov – 9 dic 2026 (UTC)",11,MUTED)
    label(.060,.728,f"México  ·  {mex.colaboradores:.0f} cuentas",15,MEXICO,"bold")
    label(.542,.728,f"México  ·  {decimal(mex.por_millon)} por millón",15,MEXICO,"bold")
    label(.060,.691,f"{mex.puesto_total:.0f}.º de 20 en total",10,INK)
    label(.542,.691,f"{mex.puesto_por_millon:.0f}.º de 20 por población",10,INK)

    panels = [
        (.060,"colaboradores","TOTAL DE COLABORADORES",[0,50,100,200,400,801],
         ["<50","50–99","100–199","200–399","400+"],
         ["#ecf2df","#c4d9b2","#8fbb89","#4d976b","#196e54"],lambda x: str(int(x))),
        (.542,"por_millon","COLABORADORES POR MILLÓN",[0,3,5,8,12,21],
         ["<3","3–<5","5–<8","8–<12","12+"],
         ["#eee9f3","#d5c8e8","#ad97d2","#865bb2","#66338e"],decimal),
    ]
    limits = countries.total_bounds
    for x, key, title, bins, ticks, colors, format_value in panels:
        ax = fig.add_axes([x-.023,.259,.448,.412],facecolor=PAPER)
        world.plot(ax=ax,color="#e4e1d7",linewidth=0)
        palette = ListedColormap(colors)
        countries.plot(ax=ax,column=key,cmap=palette,norm=BoundaryNorm(bins,len(colors),clip=True),
                       linewidth=.42,edgecolor=PAPER)
        countries[countries.iso3.eq("MEX")].boundary.plot(ax=ax,color=MEXICO,linewidth=1.5)
        ax.set(xlim=(limits[0]-170000,limits[2]+160000),ylim=(limits[1]-125000,limits[3]+160000))
        ax.set_axis_off()
        label(x,.253,title,9,INK,"bold")
        for i,(color,tick) in enumerate(zip(colors,ticks)):
            left = x+i*.077
            fig.add_artist(Rectangle((left,.218),.068,.009,transform=fig.transFigure,color=color,linewidth=0))
            label(left,.211,tick,7.8,MUTED)
        leaders = table.nlargest(3,key)
        for i,row in enumerate(leaders.itertuples(),1):
            label(x,.184-(i-1)*.025,f"{i}.  {row.pais}   {format_value(getattr(row,key))}",9,
                  MEXICO if row.iso3=="MEX" else INK,"bold" if row.iso3=="MEX" else "normal")

    label(.060,.090,"Cada cuenta se cuenta una vez por país editado. El borde rojo identifica a México.",8,MUTED)
    label(.060,.066,"© Colaboradores de OpenStreetMap · HeiGIT ohsomeNow · Banco Mundial 2025 · Natural Earth",7.5,MUTED)
    label(.060,.047,"Datos de OpenStreetMap bajo ODbL · openstreetmap.org/copyright",7.2,MUTED)
    for extension in ("png","svg"):
        fig.savefig(ROOT / "maps" / f"quien-dibuja-america-latina.{extension}")
    plt.close(fig)


def main():
    output = ROOT / "data/processed"
    output.mkdir(exist_ok=True)
    table = ranking()
    world = gpd.read_file(SOURCE / "natural-earth-50m.geojson").to_crs(8857)
    countries = world[["ADM0_A3","geometry"]].rename(columns={"ADM0_A3":"iso3"}).merge(
        table,on="iso3",validate="one_to_one")
    assert len(countries) == len(NAMES)
    countries.to_file(output/"ranking-osm.gpkg",layer="paises",index=False)
    table.to_csv(output/"ranking-osm.csv",index=False)
    render(world,countries,table)
    print(table.to_string(index=False))


if __name__ == "__main__":
    main()
