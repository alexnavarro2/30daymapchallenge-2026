"""Screen populated localities downwind of mapped waste disposal sites."""
from pathlib import Path
from zipfile import ZipFile

import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np
import pandas as pd
from pyproj import Geod, Transformer
from pyproj.enums import TransformDirection
from scipy.interpolate import RegularGridInterpolator
from scipy.io import netcdf_file
from scipy.spatial import cKDTree
from shapely import contains_xy
from shapely.geometry import Polygon

ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/"data/source"
OUT=ROOT/"data/processed"
PERIODS={"jun-ago":"Junio–agosto","sep-nov":"Septiembre–noviembre"}
CRS=6372
RADIUS=5000
HALF_ANGLE=30
MIN_SPEED=.5
PAPER,INK,MUTED,LAND="#f6f2e9","#243b3d","#526461","#e9e7d9"
SITE, WIND, NEAR="#63537f","#007d80","#bd4e2f"
GEOD=Geod(ellps="WGS84")
PROJ=Transformer.from_crs(4326,CRS,always_xy=True)


def dms(values):
    parts=values.str.strip().str.extract(r'^(\d{1,3})°\s*(\d{1,2})[′\x27]\s*(\d+(?:\.\d+)?)[″"]\s*([NSEWO])?$')
    x=parts.iloc[:,:3].astype(float).to_numpy()
    return (x[:,0]+x[:,1]/60+x[:,2]/3600)


def localities():
    fields=["ENTIDAD","MUN","LOC","NOM_LOC","LONGITUD","LATITUD","POBTOT"]
    with ZipFile(SRC/"inegi-iter-2020.zip") as archive:
        file=next(n for n in archive.namelist() if n.endswith("conjunto_de_datos_iter_00CSV20.csv"))
        data=pd.read_csv(archive.open(file),usecols=fields,dtype=str,encoding="utf-8-sig")
    mask=~data.LOC.isin(["0000","9998","9999"]) & data.LONGITUD.notna() & data.LATITUD.notna()
    data=data.loc[mask].copy()
    data["poblacion"]=pd.to_numeric(data.POBTOT,errors="coerce")
    data["lon"]=-dms(data.LONGITUD)
    data["lat"]=dms(data.LATITUD)
    data=data[data.poblacion.gt(0)].copy()
    geographic = data.lon.between(-119,-85) & data.lat.between(12,34)
    print(f"Localidades con población y coordenadas fuera de rango o sin coordenadas válidas: {(~geographic).sum()}")
    data=data.loc[geographic].copy()
    data["localidad_id"]=data.ENTIDAD+data.MUN+data.LOC
    assert data.localidad_id.is_unique
    return gpd.GeoDataFrame(data[["localidad_id","NOM_LOC","poblacion","lon","lat"]],
                            geometry=gpd.points_from_xy(data.lon,data.lat),crs=4326).to_crs(CRS)


def wind_field(period):
    arrays=[]
    for axis in ("u","v"):
        with netcdf_file(SRC/f"core-2026-{period}-{axis}.nc",mmap=False) as nc:
            field=nc.variables["VAR"]
            assert field.units==b"m s-1" and field.level_desc==b"10 m"
            lat=nc.variables["lat"][:].astype(float)
            lon=nc.variables["lon"][:].astype(float)
            grid=field[:].astype(float)
            arrays.append(RegularGridInterpolator((lat,lon),grid,bounds_error=True))
    def sample(lon,lat):
        at=np.column_stack((lat,np.asarray(lon)%360))
        east,north=(f(at) for f in arrays)
        assert np.isfinite(east).all() and np.isfinite(north).all()
        assert np.max(np.abs(east))<100 and np.max(np.abs(north))<100
        return east,north
    return sample


def bearing(east,north):
    return np.degrees(np.arctan2(east,north))%360


def spread(sites,loc,period,sample):
    east,north=sample(sites.lon,sites.lat)
    speeds=np.hypot(east,north)
    bearings=bearing(east,north)
    loc_tree=cKDTree(np.column_stack((loc.geometry.x,loc.geometry.y)))
    candidates=loc_tree.query_ball_point(np.column_stack((sites.geometry.x,sites.geometry.y)),RADIUS*1.06)
    pairs=[]
    sectors=[]
    for idx,(site,ids) in enumerate(zip(sites.itertuples(),candidates)):
        if speeds[idx]<MIN_SPEED:
            continue
        angle=bearings[idx]
        arcs=np.linspace(angle-HALF_ANGLE,angle+HALF_ANGLE,25)
        ax,ay,_=GEOD.fwd(np.repeat(site.lon,len(arcs)),np.repeat(site.lat,len(arcs)),
                         arcs,np.repeat(RADIUS,len(arcs)))
        geometry=Polygon([(site.lon,site.lat)]+list(zip(ax,ay)))
        sectors.append(dict(periodo=period,sitio=site.cve_geo,
                            rumbo_destino=angle,modulo_vector_ms=speeds[idx],geometry=geometry))
        if not ids:
            continue
        nearby=loc.iloc[ids]
        azimuth,_,distance=GEOD.inv(np.repeat(site.lon,len(ids)),np.repeat(site.lat,len(ids)),
                                  nearby.lon.to_numpy(),nearby.lat.to_numpy())
        angle_delta=np.abs((azimuth-angle+180)%360-180)
        use=(distance>0)&(distance<=RADIUS)&(angle_delta<=HALF_ANGLE)
        for row,meters in zip(nearby.iloc[np.flatnonzero(use)].itertuples(),distance[use]):
            pairs.append(dict(periodo=period,sitio=site.cve_geo,localidad_id=row.localidad_id,
                              localidad=row.NOM_LOC,distancia_m=round(meters,1)))
    return (gpd.GeoDataFrame(sectors,geometry="geometry",crs=4326).to_crs(CRS),
            pd.DataFrame(pairs))


def plot(boundary,sites,loc,sectors,connections,wind):
    fig=plt.figure(figsize=(8,10),dpi=135,facecolor=PAPER)
    def label(x,y,value,size,color=INK,weight="normal"):
        fig.text(x,y,value,fontsize=size,color=color,weight=weight,va="top")
    label(.057,.953,"30DAYMAPCHALLENGE 2026   /   DÍA 19   /   OLFATO",9,WIND,"bold")
    label(.053,.900,"¿Hacia dónde",41,INK,"bold")
    label(.053,.838,"va el olor?",41,INK,"bold")
    label(.057,.766,"Sitios de disposición final y viento regional en México",11,MUTED)
    x0,y0,x1,y1=boundary.total_bounds
    x_grid=np.linspace(x0-100000,x1+100000,150)
    y_grid=np.linspace(y0-100000,y1+100000,100)
    gx,gy=(grid.ravel() for grid in np.meshgrid(x_grid,y_grid))
    glon,glat=PROJ.transform(gx,gy,direction=TransformDirection.INVERSE)
    mainland=boundary.geometry.make_valid().union_all()
    coastal_extent=mainland.simplify(3000).buffer(230000)
    outside=(~contains_xy(coastal_extent,gx,gy)).reshape(len(y_grid),len(x_grid))
    example="13072001DF"  # Relleno sanitario de Tlanalapa, Hidalgo.
    demo=sites[sites.cve_geo.eq(example)].iloc[0]
    demo_x,demo_y=demo.geometry.x,demo.geometry.y
    name=f"{demo.nom_mun}, {demo.nom_ent}"
    demo_sectors=sectors[sectors.sitio.eq(example)].set_index("periodo")
    initial_bearing=demo_sectors.loc["jun-ago","rumbo_destino"]
    final_bearing=demo_sectors.loc["sep-nov","rumbo_destino"]
    change=abs((final_bearing-initial_bearing+180)%360-180)
    label(.057,.375,"Relleno sanitario de Tlanalapa, Hidalgo",13,INK,"bold")
    label(.057,.348,f"Giro de {change:.1f}° hacia el sur · Sector ilustrativo de 5 km y ±30°",8.6,MUTED)
    for index,(period,title) in enumerate(PERIODS.items()):
        x=.052+index*.47
        pairs=connections[connections.periodo.eq(period)]
        nearby=loc[loc.localidad_id.isin(pairs.localidad_id)]
        ax=fig.add_axes([x,.427,.425,.297],facecolor=PAPER)
        boundary.plot(ax=ax,facecolor=LAND,edgecolor="#a9b0a4",linewidth=.4)
        ax.scatter(sites.geometry.x,sites.geometry.y,s=2,c=SITE,alpha=.53,linewidths=0,zorder=2)
        ax.scatter(nearby.geometry.x,nearby.geometry.y,s=3,c=NEAR,alpha=.7,linewidths=0,zorder=3)
        u,v=wind[period](glon,glat)
        longitude,latitude,_=GEOD.fwd(glon,glat,bearing(u,v),np.hypot(u,v)*100)
        ex,ey=PROJ.transform(longitude,latitude)
        flow_x=np.ma.array((ex-gx).reshape(outside.shape),mask=outside)
        flow_y=np.ma.array((ey-gy).reshape(outside.shape),mask=outside)
        ax.streamplot(x_grid,y_grid,flow_x,flow_y,density=(1.3,1.2),color="#428884",
                      linewidth=.48,arrowsize=.55,minlength=.10,zorder=2.5)
        ax.scatter(demo_x,demo_y,s=32,facecolors="none",edgecolors=INK,zorder=5)
        ax.set(xlim=(x0-100000,x1+100000),ylim=(y0-100000,y1+100000))
        ax.set_axis_off()
        label(x,.728,f"{title} 2026",10,INK,"bold")
        label(x,.425,f"{nearby.localidad_id.nunique():,} localidades a sotavento",8.5,NEAR,"bold")

        mini=fig.add_axes([x,.141,.425,.182],facecolor=PAPER)
        local_area=loc.cx[demo_x-6000:demo_x+6000,demo_y-6000:demo_y+6000]
        mini.scatter(local_area.geometry.x,local_area.geometry.y,s=10,c="#a1a9a1")
        sector=sectors[sectors.sitio.eq(example)&sectors.periodo.eq(period)]
        sector.plot(ax=mini,facecolor="#8bc6bc",edgecolor=WIND,alpha=.66,linewidth=.8)
        angle=demo_sectors.loc[period,"rumbo_destino"]
        if index==1:
            ref_lon,ref_lat,_=GEOD.fwd(demo.lon,demo.lat,initial_bearing,RADIUS)
            ref_x,ref_y=PROJ.transform(ref_lon,ref_lat)
            mini.plot([demo_x,ref_x],[demo_y,ref_y],ls="--",color=MUTED,lw=1,zorder=4)
            mini.text(.96,.95,"– – Junio–agosto",transform=mini.transAxes,
                      ha="right",va="top",fontsize=6.5,color=MUTED)
        end_lon,end_lat,_=GEOD.fwd(demo.lon,demo.lat,angle,RADIUS)
        mini.annotate("",xy=PROJ.transform(end_lon,end_lat),xytext=(demo_x,demo_y),
                      arrowprops={"arrowstyle":"->","color":WIND,"lw":1.5},zorder=4)
        match=pairs[pairs.sitio.eq(example)]
        selection=local_area[local_area.localidad_id.isin(match.localidad_id)]
        mini.scatter(selection.geometry.x,selection.geometry.y,s=19,c=NEAR,zorder=4)
        mini.scatter(demo_x,demo_y,s=33,c=SITE,zorder=5)
        mini.set(xlim=(demo_x-5900,demo_x+5900),ylim=(demo_y-5900,demo_y+5900),aspect="equal")
        mini.set_xticks([]); mini.set_yticks([])
        mini.spines[:].set_color("#b7c3b6")
        if not selection.empty:
            row=selection.nlargest(1,"poblacion").iloc[0]
            short=row.NOM_LOC if len(row.NOM_LOC)<=24 else row.NOM_LOC[:22]+"…"
            mini.annotate(short,(row.geometry.x,row.geometry.y),xytext=(0,6),textcoords="offset points",
                          ha="center",fontsize=6.5,color=INK,clip_on=True,zorder=6)
        unit="localidad" if len(match)==1 else "localidades"
        label(x,.132,f"{len(match)} {unit} · Rumbo {angle:.1f}°",8,MUTED)
    handles=[Line2D([0],[0],marker="o",ls="none",color=SITE,label="Sitio de disposición"),
             Line2D([0],[0],marker="o",ls="none",color=NEAR,label="Localidad a sotavento"),
             Line2D([0],[0],color=WIND,label="Líneas de flujo del viento medio")]
    fig.legend(handles=handles,loc="lower left",bbox_to_anchor=(.048,.080),ncol=3,
               fontsize=8,frameon=False,labelcolor=INK,markerscale=.6)
    label(.057,.069,"El sector señala cercanía y dirección. La presencia de olor requiere medición.",8.1,MUTED)
    label(.057,.043,"Viento · NOAA CORe / PSL 2026   |   Sitios · INEGI CNGMD 2023   |   Localidades · ITER 2020",7.5,MUTED)
    for ext in ("png","svg"):
        fig.savefig(ROOT/"maps"/f"dia-19-hacia-donde-va-el-olor.{ext}",dpi=135)
    plt.close(fig)
    return example,name


def main():
    OUT.mkdir(exist_ok=True)
    sites=gpd.read_file(f"/vsizip/{SRC/'inegi-rsu-2023.zip'}/conjunto_de_datos/rsu_2023_sitio_disposicion.shp")
    assert len(sites)==sites.cve_geo.nunique()==2250
    coords=sites.to_crs(4326).geometry
    sites["lon"],sites["lat"]=coords.x,coords.y
    sites=sites.to_crs(CRS)
    selected=sites[sites.cali_pos.eq("Definida")]
    boundary=gpd.read_file(SRC/"marco-2025-entidades.zip").to_crs(CRS)
    loc=localities()
    fields={p:wind_field(p) for p in PERIODS}
    results=[spread(selected,loc,p,fields[p]) for p in PERIODS]
    sectors=pd.concat([s for s,_ in results],ignore_index=True)
    links=pd.concat([l for _,l in results],ignore_index=True)
    locations=loc[loc.localidad_id.isin(links.localidad_id)]
    path=OUT/"viento-residuos.gpkg"
    for name,layer in [("sitios",sites),("sectores",sectors),("localidades",locations)]:
        layer.to_file(path,layer=name,driver="GPKG",index=False)
    links.to_csv(OUT/"sitios-localidades.csv",index=False)
    example,name=plot(boundary,sites,loc,sectors,links,fields)
    print(len(sites),len(selected),len(loc),example,name)
    print(links.groupby("periodo").agg(localidades=("localidad_id","nunique"),
                                      sitios=("sitio","nunique"),vinculos=("sitio","size")))
    print(links[links.sitio.eq(example)].groupby("periodo").size())


if __name__=="__main__":
    main()
