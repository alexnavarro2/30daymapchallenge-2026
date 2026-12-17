"""Compare USDA coffee forecasts and population across Latin America."""
from pathlib import Path
import json

import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.patches import Rectangle, Circle
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data/source"
OUTPUT = ROOT / "data/processed"
COUNTRIES = {
    "ARG":("AR","Argentina"), "BOL":("BL","Bolivia"), "BRA":("BR","Brasil"),
    "CHL":("CI","Chile"), "COL":("CO","Colombia"), "CRI":("CS","Costa Rica"),
    "CUB":("CU","Cuba"), "DOM":("DR","Rep. Dominicana"), "ECU":("EC","Ecuador"),
    "SLV":("ES","El Salvador"), "GTM":("GT","Guatemala"), "HTI":("HA","Haití"),
    "HND":("HO","Honduras"), "MEX":("MX","México"), "NIC":("NU","Nicaragua"),
    "PAN":("PN","Panamá"), "PRY":("PA","Paraguay"), "PER":("PE","Perú"),
    "URY":("UY","Uruguay"), "VEN":("VE","Venezuela"),
}
PAPER, INK, MUTED, MEXICO, GRAY = "#f7f0e4","#352820","#62584e","#a2442f","#c5c2bd"


def indicators(cut, month):
    table = pd.DataFrame([(iso,usda,name) for iso,(usda,name) in COUNTRIES.items()],
                         columns=["iso3","usda","pais"])
    psd = pd.read_csv(SOURCE/f"psd-{cut}.zip",dtype={"Commodity_Code":str})
    scope = psd.loc[psd.Commodity_Code.eq("0711100") & psd.Market_Year.eq(2026) &
                    psd.Country_Code.isin(table.usda)]
    assert set(zip(scope.Calendar_Year,scope.Month)) == {(2026,month)}
    assert set(scope.Unit_Description)=={"(1000 60 KG BAGS)"}
    fields = {"Production":"produccion_miles_sacos","Domestic Consumption":"consumo_miles_sacos"}
    values = (scope[scope.Attribute_Description.isin(fields)]
              .pivot(index="Country_Code",columns="Attribute_Description",values="Value")
              .rename(columns=fields))
    table = table.merge(values,left_on="usda",right_index=True,validate="one_to_one",how="left")
    active = scope.groupby("Country_Code").Value.apply(lambda values: (values!=0).any())
    table["balance_con_datos"] = table.usda.map(active).fillna(False)
    published = table[list(fields.values())].where(table.balance_con_datos,axis=0)
    table["produccion_millones_sacos"] = published.produccion_miles_sacos / 1000
    population = json.loads((SOURCE/"world-bank-2025.json").read_text())[1]
    assert all(r["date"]=="2025" and r["indicator"]["id"]=="SP.POP.TOTL" for r in population)
    table["poblacion_2025"] = table.iso3.map({r["countryiso3code"]:r["value"] for r in population})
    assert table.poblacion_2025.gt(0).all()
    table["consumo_kg_por_habitante"] = published.consumo_miles_sacos * 60000 / table.poblacion_2025
    for column,rank in [("produccion_millones_sacos","puesto_produccion"),
                        ("consumo_kg_por_habitante","puesto_consumo")]:
        table[rank] = table[column].rank(ascending=False,method="min").astype("Int64")
    return table


# Positions follow the regional layout, with space added around Central America and the Caribbean.
LAYOUT = {
    "MEX":(19,66), "GTM":(27,55), "SLV":(28,49), "HND":(37,51),
    "NIC":(41,45), "CRI":(42,38), "PAN":(49,35), "CUB":(46,65),
    "HTI":(56,60), "DOM":(67,59), "COL":(60,32), "VEN":(72,40),
    "ECU":(49,24), "PER":(53,15), "BRA":(82,19), "BOL":(64,7),
    "PRY":(71,-3), "URY":(77,-13), "ARG":(64,-20), "CHL":(52,-14),
}
BROWN = LinearSegmentedColormap.from_list("coffee",["#bb955d","#9b5d37","#653b28","#39231d"])
SCALE = Normalize(0,7,clip=True)
BACKGROUND = "#f6ead7"
ACCENT = "#9b4038"


def fmt(value, decimals=2):
    return f"{value:.{decimals}f}".replace(".",",")


def stain(ax, x, y, radius, color, seed):
    rng = np.random.default_rng(seed)
    angle = np.linspace(0,2*np.pi,320)
    wave = 1 + .024*np.sin(7*angle+seed) + .013*np.sin(13*angle)
    for factor,width,alpha in [(1.02,1.0,.18),(1,3.0,.7),(.95,1.25,.45)]:
        r = radius * wave * factor
        ax.plot(x+r*np.cos(angle),y+r*np.sin(angle),color=color,lw=width,alpha=alpha,
                solid_capstyle="round")
    for _ in range(16):
        t = rng.uniform(0,2*np.pi)
        r = radius * rng.uniform(.94,1.12)
        ax.scatter(x+r*np.cos(t),y+r*np.sin(t),s=rng.uniform(.4,3),color=color,alpha=.38)


def render(table):
    fig=plt.figure(figsize=(8,10),dpi=135,facecolor=BACKGROUND)
    def label(x,y,value,size,color=INK,weight="normal"):
        fig.text(x,y,value,fontsize=size,color=color,weight=weight,va="top")
    label(.064,.956,"#30DAYMAPCHALLENGE 2026   /   DÍA 25   /   ¿ESTO ES UN MAPA?",8.7,MUTED,"bold")
    label(.058,.914,"América Latina",40,INK,"bold")
    label(.058,.854,"sobre un mantel",40,INK,"bold")
    label(.064,.780,"Pronóstico cafetero 2026/27 · Revisión USDA del 16 de diciembre",10,MUTED)
    ax=fig.add_axes([.060,.205,.88,.548],facecolor=BACKGROUND)
    ax.set(xlim=(5,99),ylim=(-26,74),aspect="equal")
    for x in range(7,99,5):
        ax.axvline(x,color="#b38f65",alpha=.09,lw=.65)
    for y in range(-25,74,5):
        ax.axhline(y,color="#b38f65",alpha=.09,lw=.65)
    ax.set_axis_off()
    for idx,row in enumerate(table.itertuples()):
        x,y=LAYOUT[row.iso3]
        amount=row.produccion_millones_sacos_dic
        rate=row.consumo_kg_por_habitante_dic
        radius=1.0
        if pd.isna(amount):
            ax.scatter(x,y,s=23,marker="x",color="#8b8074",lw=.8)
        elif amount == 0:
            ax.scatter(x,y,s=14,color=BROWN(SCALE(rate)))
        else:
            radius=12.8*np.sqrt(amount/72.5)
            stain(ax,x,y,radius,BROWN(SCALE(rate)),idx)
        if row.iso3=="MEX":
            ax.add_patch(Circle((x,y),radius+1.5,fill=False,color=ACCENT,linewidth=1.3))
        ax.text(x,y-radius-1.4,"México" if row.iso3=="MEX" else row.iso3,
                ha="center",va="top",fontsize=8 if row.iso3=="MEX" else 6.7,
                color=ACCENT if row.iso3=="MEX" else INK,weight="bold")
    label(.065,.207,"Área de la marca · Producción de café",8.6,INK,"bold")
    label(.065,.183,"Punto · Producción cero    × · Sin estimación utilizable",7.7,MUTED)
    label(.548,.207,"Tono · Consumo por habitante",8.6,INK,"bold")
    for i,n in enumerate([0,2,4,6]):
        x=.55+i*.081
        fig.add_artist(Rectangle((x,.169),.073,.012,transform=fig.transFigure,facecolor=BROWN(SCALE(n))))
        label(x,.164,str(n)+(" kg" if i==3 else ""),7,MUTED)
    mx=table.set_index("iso3").loc["MEX"]
    label(.064,.128,f"México  ·  {mx.puesto_produccion_jul}.º → {mx.puesto_produccion_dic}.º en producción",10,ACCENT,"bold")
    label(.548,.128,f"{mx.puesto_consumo_jul}.º → {mx.puesto_consumo_dic}.º en consumo",10,ACCENT,"bold")
    label(.064,.099,f"{fmt(mx.produccion_millones_sacos_dic,3)} millones de sacos de 60 kg",8,MUTED)
    label(.548,.099,f"{fmt(mx.consumo_kg_por_habitante_dic)} kg de café verde equivalente por habitante",8,MUTED)
    label(.064,.055,"USDA FAS · Julio y diciembre de 2026  /  Población 2025 · Banco Mundial",7.4,MUTED)
    for ext in ("png","svg"):
        fig.savefig(ROOT/"maps"/f"america-latina-sobre-un-mantel.{ext}")
    plt.close(fig)


def main():
    OUTPUT.mkdir(exist_ok=True)
    july=indicators("julio",7)
    dec=indicators("diciembre",12)
    table=july.merge(dec,on=["iso3","usda","pais","poblacion_2025"],suffixes=("_jul","_dic"),validate="one_to_one")
    assert len(table)==20
    table.to_csv(OUTPUT/"comparacion-cafe.csv",index=False)
    countries=gpd.read_file(SOURCE/"natural-earth-50m.geojson")[["ADM0_A3","geometry"]]
    layer=countries.rename(columns={"ADM0_A3":"iso3"}).merge(table,on="iso3",validate="one_to_one")
    assert len(layer)==20
    layer.to_file(OUTPUT/"comparacion-cafe.gpkg",layer="paises",index=False)
    render(table)
    print(table[table.iso3.eq("MEX")].to_string(index=False))


if __name__=="__main__":
    main()
