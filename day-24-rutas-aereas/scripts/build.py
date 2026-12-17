from pathlib import Path

import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from openpyxl import load_workbook
from pyproj import Geod
from shapely.geometry import LineString

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data/source"
OUT = ROOT / "data/processed"
REGION = set("Argentina|Belice|Bolivia|Brasil|Chile|Colombia|Costa Rica|Cuba|Ecuador|El Salvador|Guatemala|Haiti|Honduras|Nicaragua|Panama|Paraguay|Peru|Republica Dominicana|Uruguay|Venezuela".split("|"))
AIRPORTS = {
    "MEXICO":"MEX", "SANTA LUCÍA":"NLU", "CANCUN":"CUN", "MERIDA":"MID",
    "GUADALAJARA":"GDL", "MONTERREY":"MTY", "SAN JOSÉ DEL CABO":"SJD",
    "BELICE":"BZE", "BOGOTA":"BOG", "CALI":"CLO", "CARTAGENA DE INDIAS":"CTG",
    "MEDELLIN":"MDE", "SAO PAULO":"GRU", "BRASILIA":"BSB", "BUENOS AIRES":"EZE",
    "CAMAGUEY":"CMW", "LA HABANA":"HAV", "CARACAS":"CCS", "GUATEMALA":"GUA",
    "LIMA":"LIM", "PANAMA":"PTY", "PUNTA CANA":"PUJ", "SANTO DOMINGO,REP DOM":"SDQ",
    "SAN JOSE, COSTA RICA":"SJO", "SANTIAGO DE CHILE":"SCL", "MANAGUA":"MGA",
    "SAN PEDRO SULA":"SAP", "SAN SALVADOR":"SAL", "COMAYAGUA":"XPL", "QUITO":"UIO",
    "VALENCIA, Venezuela":"VLN",
}
GEOD = Geod(ellps="WGS84")
BG, INK, MUTED = "#102430", "#f5f0dc", "#adbec1"
COLORS = {"MEX":"#f8bd66","CUN":"#67d8cc","NLU":"#f294a8"}
OTHER = "#aabcf5"


def month(year):
    book = load_workbook(SRC/f"afac-{year}.xlsx", read_only=True, data_only=True)
    with_rows = book["REG INT"].values
    headers = [next(with_rows) for _ in range(6)]
    assert str(year) in str(headers[2])
    assert headers[5][13] == headers[5][26] == "Oct/Oct"
    pairs = []
    for row in with_rows:
        a, b, c, d = row[:4]
        if b == "Mexico" and d in REGION:
            origin, destination, country = a, c, d
        elif d == "Mexico" and b in REGION:
            origin, destination, country = c, a, b
        else:
            continue
        flights, passengers = row[13] or 0, row[26] or 0
        if passengers > 0:
            assert flights > 0
            pairs.append((AIRPORTS[origin], AIRPORTS[destination], country, passengers, flights))
    book.close()
    frame = pd.DataFrame(pairs, columns=["mexico","destino","pais","pasajeros","vuelos"])
    return frame.groupby(["mexico","destino","pais"], as_index=False).sum()


def render(land, airports, routes, prior):
    fig = plt.figure(figsize=(8,10),dpi=135,facecolor=BG)
    def text(x,y,value,size,color=INK,weight="normal",align="left"):
        fig.text(x,y,value,fontsize=size,color=color,weight=weight,va="top",ha=align)
    def number(n):
        return f"{n:,.0f}".replace(","," ")
    text(.058,.954,"#30DAYMAPCHALLENGE 2026   /   DÍA 24   /   REDES",9,MUTED,"bold")
    text(.054,.906,"México, sin escalas",36,INK,"bold")
    text(.058,.839,"Rutas aéreas directas con América Latina y Belice",11,MUTED)
    text(.058,.800,"OCTUBRE DE 2026  ·  VUELOS REGULARES  ·  AMBOS SENTIDOS",8,MUTED,"bold")
    ax=fig.add_axes([.033,.161,.64,.607],facecolor=BG)
    land.plot(ax=ax,color="#27404a",edgecolor="#54707a",linewidth=.45)
    for row in routes.sort_values("pasajeros_2026").itertuples():
        x,y=row.geometry.xy
        ax.plot(x,y,color=COLORS.get(row.mexico,OTHER),alpha=.8,
                linewidth=.25+3.2*np.sqrt(row.pasajeros_2026/routes.pasajeros_2026.max()))
    airports.plot(ax=ax,color=INK,markersize=8,zorder=3)
    notes={"MEX":(-7,-10),"NLU":(-7,9),"CUN":(6,5),"BOG":(8,3),"PTY":(-9,-6),
           "GRU":(7,4),"EZE":(7,-4),"LIM":(-7,-5),"SCL":(-7,4),"SJD":(-7,6),"PUJ":(7,5)}
    for row in airports.itertuples():
        if row.code in notes:
            dx,dy=notes[row.code]
            ax.annotate(row.code,(row.geometry.x,row.geometry.y),xytext=(dx,dy),
                        textcoords="offset points",color=INK,fontsize=7,weight="bold",
                        ha="left" if dx>0 else "right")
    ax.set(xlim=(-10_900_000,-3_250_000),ylim=(-5_650_000,3_600_000))
    ax.set_axis_off()
    x=.659
    text(x,.748,number(routes.pasajeros_2026.sum()),24,"#f8bd66","bold")
    text(x,.706,"pasajeros registrados",9,MUTED)
    text(x,.671,f"{len(routes)} rutas  ·  {routes.pais.nunique()} países",10,INK,"bold")
    change=(routes.pasajeros_2026.sum()/prior.pasajeros.sum()-1)*100
    text(x,.635,f"{change:+.1f}% frente a oct. 2025".replace(".",","),9,MUTED)
    text(x,.565,"RUTAS CON MÁS PASAJEROS",8,MUTED,"bold")
    for i,row in enumerate(routes.nlargest(5,"pasajeros_2026").itertuples()):
        y=.53-i*.044
        text(x,y,f"{row.mexico}–{row.destino}",9,INK,"bold")
        text(.942,y,number(row.pasajeros_2026),9,INK,align="right")
    for i,(label,color) in enumerate([("AICM · MEX",COLORS["MEX"]),("Cancún · CUN",COLORS["CUN"]),
                                     ("AIFA · NLU",COLORS["NLU"]),("Otros aeropuertos",OTHER)]):
        text(x,.277-i*.027,label,8.5,color,"bold")
    text(.058,.116,"El grosor de cada línea representa los pasajeros del mes.",9,MUTED)
    text(.058,.086,"AFAC · Estadística operacional origen–destino  /  OurAirports · Natural Earth",7.8,MUTED)
    for ext in ("png","svg"):
        fig.savefig(ROOT/"maps"/f"mexico-sin-escalas.{ext}")
    plt.close(fig)


def main():
    OUT.mkdir(exist_ok=True)
    now, prior=month(2026),month(2025)
    keys=["mexico","destino","pais"]
    comparison=now.merge(prior,on=keys,how="outer",suffixes=("_2026","_2025"),validate="one_to_one")
    for field in ["pasajeros_2026","pasajeros_2025","vuelos_2026","vuelos_2025"]:
        comparison[field]=comparison[field].fillna(0).astype(int)
    comparison["cambio_pasajeros"]=comparison.pasajeros_2026-comparison.pasajeros_2025
    comparison.to_csv(OUT/"rutas-octubre-comparacion.csv",index=False)
    active=comparison[comparison.pasajeros_2026.gt(0)].copy()
    points=pd.read_csv(SRC/"ourairports.csv").set_index("iata_code")
    codes=sorted(set(active.mexico)|set(active.destino))
    points=points.loc[codes,["name","iso_country","longitude_deg","latitude_deg"]]
    assert points.index.is_unique and points.notna().all().all()
    assert points.loc[active.mexico,"iso_country"].eq("MX").all()
    def path(row):
        a,b=(tuple(points.loc[c,["longitude_deg","latitude_deg"]]) for c in (row.mexico,row.destino))
        return LineString([a,*GEOD.npts(*a,*b,40),b])
    routes=gpd.GeoDataFrame(active,geometry=[path(row) for row in active.itertuples()],crs=4326)
    airports=gpd.GeoDataFrame(points.reset_index(names="code"),geometry=gpd.points_from_xy(
        points.longitude_deg,points.latitude_deg),crs=4326)
    land=gpd.read_file(SRC/"natural-earth-50m.geojson")
    land=land[land.CONTINENT.isin(["North America","South America"])][["ADMIN","geometry"]]
    for name,layer in [("rutas",routes),("aeropuertos",airports),("limites",land)]:
        layer.to_file(OUT/"rutas-aereas.gpkg",layer=name,index=False)
    render(land.to_crs(8857),airports.to_crs(8857),routes.to_crs(8857),prior)
    print(len(active),active.pais.nunique(),active.pasajeros_2026.sum(),prior.pasajeros.sum())
    print(active.nlargest(5,"pasajeros_2026").to_string(index=False))


if __name__=="__main__":
    main()
