"""Compare geodesic distances from two Latin American capital airports."""
from pathlib import Path

import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle
import numpy as np
import pandas as pd
from pyproj import CRS, Geod
from shapely.geometry import LineString

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data/source"
OUTPUT = ROOT / "data/processed"
GEOD = Geod(ellps="WGS84")
CAPITALS = {
    "MEX": ("Ciudad de México","MX"), "BOG": ("Bogotá","CO"),
    "GUA": ("Ciudad de Guatemala","GT"), "SAL": ("San Salvador","SV"),
    "XPL": ("Tegucigalpa","HN"), "MGA": ("Managua","NI"), "SJO": ("San José","CR"),
    "PTY": ("Ciudad de Panamá","PA"), "HAV": ("La Habana","CU"),
    "SDQ": ("Santo Domingo","DO"), "PAP": ("Puerto Príncipe","HT"),
    "UIO": ("Quito","EC"), "LIM": ("Lima","PE"), "SRE": ("Sucre","BO"),
    "SCL": ("Santiago","CL"), "EZE": ("Buenos Aires","AR"), "MVD": ("Montevideo","UY"),
    "ASU": ("Asunción","PY"), "BSB": ("Brasilia","BR"), "CCS": ("Caracas","VE"),
}
ORIGINS = ("MEX","BOG")
RADII = tuple(range(1000, 8001, 1000))
PAPER, INK, MUTED, LAND, RING = "#f6f2e8", "#233635", "#50635f", "#e0e4d8", "#9baea3"
PALETTE = {"MEX":"#9f412a","BOG":"#126d6c"}


def sources():
    records = pd.read_csv(SOURCE/"ourairports.csv",usecols=[
        "iata_code","iso_country","name","ident","latitude_deg","longitude_deg","type"])
    records = records[records.iata_code.isin(CAPITALS)].copy().set_index("iata_code",verify_integrity=True)
    assert set(records.index) == set(CAPITALS) and records.type.ne("closed").all()
    assert all(records.loc[code,"iso_country"] == country for code,(_,country) in CAPITALS.items())
    records["capital"] = records.index.map({code: name for code,(name,_) in CAPITALS.items()})
    return gpd.GeoDataFrame(records.reset_index(),geometry=gpd.points_from_xy(
        records.longitude_deg,records.latitude_deg),crs=4326)


def distances(airports):
    rings, paths = [], []
    for code in ORIGINS:
        start = airports.set_index("iata_code").loc[code].geometry
        for end in airports.itertuples():
            if end.iata_code == code:
                continue
            azimuth,_,meters = GEOD.inv(start.x,start.y,end.geometry.x,end.geometry.y)
            waypoints = GEOD.npts(start.x,start.y,end.geometry.x,end.geometry.y,60)
            paths.append(dict(origen=code,destino=end.iata_code,capital=end.capital,
                              distancia_km=meters/1000,rumbo_grados=azimuth%360,
                              geometry=LineString([start,*waypoints,end.geometry])))
        bearings = np.linspace(0,360,361)
        for radius in RADII:
            lon,lat,_ = GEOD.fwd(np.full_like(bearings,start.x),np.full_like(bearings,start.y),
                                 bearings,np.full_like(bearings,radius*1000))
            rings.append(dict(origen=code,radio_km=radius,geometry=LineString(zip(lon,lat))))
    return (gpd.GeoDataFrame(paths,crs=4326),gpd.GeoDataFrame(rings,crs=4326))


def km(value):
    return f"{value:,.0f}".replace(","," ")


def centered_crs(origin):
    return CRS.from_proj4(
        f"+proj=aeqd +lat_0={origin.latitude_deg} +lon_0={origin.longitude_deg} +datum=WGS84 +units=m")


def render(airports, paths, rings, land):
    fig = plt.figure(figsize=(8,10),dpi=135,facecolor=PAPER)
    def label(x,y,t,size,color=INK,weight="normal"):
        fig.text(x,y,t,fontsize=size,va="top",color=color,weight=weight)

    label(.058,.953,"#30DAYMAPCHALLENGE 2026   /   DÍA 22   /   PROYECCIONES",9,MUTED,"bold")
    label(.055,.900,"¿Qué tan lejos queda",36,INK,"bold")
    label(.055,.844,"América Latina?",36,INK,"bold")
    label(.058,.773,"La distancia cambia según desde dónde midas.",12,MUTED)
    selected = ["HAV","UIO","LIM","BSB","EZE"]
    annotations = {"MEX":(7,6),"BOG":(7,6),"HAV":(7,5),"UIO":(-7,-8),
                   "LIM":(-7,-7),"BSB":(6,4),"EZE":(7,-7)}
    names = {code: CAPITALS[code][0] for code in selected}
    for index, code in enumerate(ORIGINS):
        other = ORIGINS[1-index]
        x = (.058,.535)[index]
        origin = airports.set_index("iata_code").loc[code]
        crs = centered_crs(origin)
        ax = fig.add_axes([x-.012,.344,.429,.353],facecolor=PAPER)
        disk = Circle((0,0),8e6,transform=ax.transData,facecolor="#eaf0ec",edgecolor="none")
        ax.add_patch(disk)
        land.to_crs(crs).plot(ax=ax,facecolor=LAND,edgecolor="#bac5ba",linewidth=.28,zorder=2)
        ax.collections[-1].set_clip_path(disk)
        rings[rings.origen.eq(code)].to_crs(crs).plot(ax=ax,color=RING,linewidth=.45,zorder=3)
        routes = paths[paths.origen.eq(code) & paths.destino.isin([other,*selected])]
        routes.to_crs(crs).plot(ax=ax,color=PALETTE[code],linewidth=.48,alpha=.67,zorder=4)
        points = airports.to_crs(crs).set_index("iata_code")
        points.plot(ax=ax,color=INK,markersize=6,zorder=5)
        points.loc[[code]].plot(ax=ax,color=PALETTE[code],markersize=33,zorder=7)
        for dest in (other,*selected):
            point = points.loc[dest].geometry
            dx,dy = annotations[dest]
            short = {"MEX":"CDMX","BOG":"Bogotá","HAV":"La Habana","UIO":"Quito",
                     "LIM":"Lima","BSB":"Brasilia","EZE":"Buenos Aires"}[dest]
            ax.annotate(short,(point.x,point.y),xytext=(dx,dy),textcoords="offset points",
                        fontsize=5.8,color=INK,ha="left" if dx>0 else "right",zorder=8)
        ax.set(xlim=(-8.3e6,8.3e6),ylim=(-8.3e6,8.3e6),aspect="equal")
        ax.set_axis_off()
        label(x,.711,f"DESDE {origin.capital.upper()} · {code}",10,PALETTE[code],"bold")
        label(x,.340,"DISTANCIAS DESDE EL CENTRO",8,PALETTE[code],"bold")
        dist = routes.set_index("destino").distancia_km
        for i,dest in enumerate([other,*selected]):
            y = .307-i*.028
            label(x,y,names.get(dest,CAPITALS[dest][0]),9)
            fig.text(x+.37,y,f"{km(dist[dest])} km",fontsize=9,va="top",ha="right",color=INK)
            fig.add_artist(plt.Line2D([x,x+.37],[y-.018,y-.018],transform=fig.transFigure,
                                     linewidth=.4,color="#cdd3c9"))
    label(.058,.120,"Cada anillo marca 1 000 km · 20 capitales representadas por aeropuertos de referencia.",8.5,MUTED)
    label(.058,.091,"Proyección azimutal equidistante · Distancias geodésicas entre aeropuertos.",8.5,MUTED)
    label(.058,.061,"OurAirports · corte del 10 dic 2026  /  Límites · Natural Earth 1:50m",8,MUTED)
    for extension in ("png","svg"):
        fig.savefig(ROOT/"maps"/f"que-tan-lejos-america-latina.{extension}")
    plt.close(fig)


def main():
    OUTPUT.mkdir(exist_ok=True)
    airports = sources()
    paths, rings = distances(airports)
    assert len(paths)==38 and len(rings)==16
    lookup = paths.set_index(["origen","destino"]).distancia_km
    assert np.isclose(lookup["MEX","BOG"],lookup["BOG","MEX"])
    assert paths.distancia_km.max() < RADII[-1]
    land = gpd.read_file(SOURCE/"natural-earth-50m.geojson")
    land = land[land.CONTINENT.isin(["North America","South America"])][["ADMIN","geometry"]]
    world_path = OUTPUT/"distancias-latinoamerica.build.gpkg"
    world_path.unlink(missing_ok=True)
    for name, layer in [("aeropuertos",airports),("geodesicas",paths),("limites",land)]:
        layer.to_file(world_path,layer=name,index=False)
    for code in ORIGINS:
        origin = airports.set_index("iata_code").loc[code]
        rings[rings.origen.eq(code)].to_crs(centered_crs(origin)).to_file(
            world_path,layer=f"anillos_{code.lower()}",index=False)
    world_path.replace(OUTPUT/"distancias-latinoamerica.gpkg")
    paths.drop(columns="geometry").to_csv(OUTPUT/"distancias.csv",index=False)
    render(airports,paths,rings,land)
    print(paths.pivot(index="capital",columns="origen",values="distancia_km").round(1).to_string())


if __name__=="__main__":
    main()
