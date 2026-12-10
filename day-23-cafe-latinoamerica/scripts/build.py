"""Compare USDA coffee forecasts and population across Latin America."""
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


def indicators():
    table = pd.DataFrame([(iso,usda,name) for iso,(usda,name) in COUNTRIES.items()],
                         columns=["iso3","usda","pais"])
    psd = pd.read_csv(SOURCE/"psd_coffee_csv.zip",dtype={"Commodity_Code":str})
    scope = psd.loc[psd.Commodity_Code.eq("0711100") & psd.Market_Year.eq(2026) &
                    psd.Country_Code.isin(table.usda)]
    assert set(zip(scope.Calendar_Year,scope.Month)) == {(2026,7)}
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


def fmt(value):
    return f"{value:.2f}".replace(".",",")


def render(world, region, table):
    fig=plt.figure(figsize=(8,10),dpi=135,facecolor=PAPER)
    def label(x,y,value,size,color=INK,weight="normal"):
        fig.text(x,y,value,fontsize=size,color=color,weight=weight,va="top")
    label(.060,.951,"#30DAYMAPCHALLENGE 2026   /   DÍA 23   /   SABOR",9,MUTED,"bold")
    label(.055,.901,"América Latina",40,INK,"bold")
    label(.055,.837,"en una taza",40,INK,"bold")
    label(.060,.755,"Dónde se cultiva café y dónde se consume más por persona",10.5,MUTED)
    label(.060,.716,"PRONÓSTICO 2026/27  ·  USDA, CORTE DE JULIO DE 2026",8.5,MUTED,"bold")
    mexico=table.set_index("iso3").loc["MEX"]
    specs=[
        (.060,"produccion_millones_sacos","PRODUCCIÓN", "puesto_produccion","millones de sacos",
         [0,.000001,1,5,15,80],["0","<1","1–<5","5–<15","15+"],
         ["#eee2d1","#e0c19b","#c79360","#a36239","#713c29"]),
        (.540,"consumo_kg_por_habitante","CONSUMO POR HABITANTE","puesto_consumo","kg por habitante",
         [0,1,2,3,5,8],["<1","1–<2","2–<3","3–<5","5+"],
         ["#e9edcf","#c7d2a2","#a6bc78","#6c9a58","#366446"]),
    ]
    x0,y0,x1,y1=region.total_bounds
    for x,key,title,rank,unit,bins,ticks,colors in specs:
        mexico_value = f"{mexico[key]:.3f}".replace(".",",") if rank=="puesto_produccion" else fmt(mexico[key])
        label(x,.665,f"México · {mexico_value} {unit}",11.5,MEXICO,"bold")
        label(x,.635,f"{mexico[rank]}.º de {table[key].notna().sum()} países con datos",9,MUTED)
        ax=fig.add_axes([x-.023,.265,.448,.356],facecolor=PAPER)
        world.plot(ax=ax,color="#e9e1d5",linewidth=0)
        region.plot(ax=ax,column=key,cmap=ListedColormap(colors),
                    norm=BoundaryNorm(bins,len(colors),clip=True),
                    edgecolor=PAPER,linewidth=.4,missing_kwds={"color":GRAY})
        region[region.iso3.eq("MEX")].boundary.plot(ax=ax,color=MEXICO,linewidth=1.4)
        ax.set(xlim=(x0-170000,x1+160000),ylim=(y0-125000,y1+160000))
        ax.set_axis_off()
        label(x,.261,title,9,INK,"bold")
        for i,(color,tick) in enumerate(zip(colors,ticks)):
            left=x+i*.074
            fig.add_artist(Rectangle((left,.226),.065,.009,transform=fig.transFigure,color=color,linewidth=0))
            label(left,.219,tick,7.5,MUTED)
        for i,row in enumerate(table.nlargest(3,key).itertuples(),1):
            label(x,.187-(i-1)*.023,f"{i}.  {row.pais}   {fmt(getattr(row,key))}",9)
    fig.add_artist(Rectangle((.060,.105),.015,.009,transform=fig.transFigure,color=GRAY,linewidth=0))
    label(.082,.116,"Sin estimación utilizable en USDA  ·  El borde terracota identifica a México.",7.7,MUTED)
    label(.060,.089,"Sacos de 60 kg · Consumo en equivalente de café verde · Población de 2025",8,MUTED)
    label(.060,.060,"USDA FAS / PSD · Banco Mundial · Límites: Natural Earth",8,MUTED)
    for extension in ("png","svg"):
        fig.savefig(ROOT/"maps"/f"america-latina-en-una-taza.{extension}")
    plt.close(fig)


def main():
    OUTPUT.mkdir(exist_ok=True)
    table=indicators()
    world=gpd.read_file(SOURCE/"natural-earth-50m.geojson").to_crs(8857)
    region=world[["ADM0_A3","geometry"]].rename(columns={"ADM0_A3":"iso3"}).merge(
        table,on="iso3",validate="one_to_one")
    assert len(region)==20
    region.to_file(OUTPUT/"cafe-latinoamerica.gpkg",layer="paises",index=False)
    table.to_csv(OUTPUT/"cafe-latinoamerica.csv",index=False)
    render(world,region,table)
    print(table.to_string(index=False))


if __name__=="__main__":
    main()
