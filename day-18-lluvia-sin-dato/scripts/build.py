"""Compare zero, recorded precipitation, and gaps in Mexico’s NOAA SSOD v2 data."""
from pathlib import Path
from zipfile import ZipFile

import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import MaxNLocator
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT/"data/source"
OUT = ROOT/"data/processed"
FIELDS = {"STATION":"estacion", "Station_name":"nombre", "DATE":"fecha",
          "LATITUDE":"latitud", "LONGITUDE":"longitud", "total_precipitation":"valor_mm",
          "total_precipitation_Measurement_Code":"codigo"}
MONTHS = ["Ene","Feb","Mar","Abr","May","Jun","Jul","Ago","Sep","Oct","Nov"]
COLORS = {"Con precipitación":"#007990", "Cero registrado":"#b56826",
          "Registro incompleto":"#a35a85", "Sin dato válido":"#686572"}
PAPER, INK, MUTED = "#f7f4eb","#22353f","#4c5b61"
CUTOFF = pd.Timestamp("2026-12-10")
FINAL = "2026-11"


def records():
    with ZipFile(SOURCE/"noaa-ssod-v2-2026-mexico.zip") as archive:
        daily=pd.concat([pd.read_csv(archive.open(name),usecols=list(FIELDS),keep_default_na=False,
                                     dtype={"total_precipitation_Measurement_Code":str})
                         for name in archive.namelist()],ignore_index=True).rename(columns=FIELDS)
    daily["fecha"]=pd.to_datetime(daily.fecha,format="%Y-%m-%d")
    daily=daily[daily.fecha<=CUTOFF].copy()
    daily["valor_mm"]=pd.to_numeric(daily.valor_mm,errors="coerce")
    assert len(daily) and not daily.duplicated(["estacion","fecha"]).any()
    daily["valido"]=daily.valor_mm.ge(0) & (daily.codigo.str.fullmatch(r"[1-9]|1[0-9]|2[0-4]")
                                          | daily.codigo.isin(["D","F","G"]))
    daily["mes"]=daily.fecha.dt.to_period("M")
    return daily


def monthly(daily, stations):
    group=daily[daily.valido].groupby(["estacion","mes"]).agg(
        dias_validos=("fecha","size"), suma_mm=("valor_mm","sum"))
    # Use the same station set across all closed months.
    months=pd.period_range("2026-01",FINAL,freq="M")
    index=pd.MultiIndex.from_product([sorted(daily.estacion.unique()),months],names=group.index.names)
    summary=group.reindex(index).reset_index()
    summary["dias_validos"]=summary.dias_validos.fillna(0).astype(int)
    summary["dias_esperados"]=summary.mes.dt.days_in_month
    complete=summary.dias_validos.eq(summary.dias_esperados)
    summary["acumulado_mm"]=summary.suma_mm.where(complete)
    summary["estado_registro"]="Registro incompleto"
    summary.loc[summary.dias_validos.eq(0),"estado_registro"]="Sin dato válido"
    summary.loc[complete,"estado_registro"]="Con precipitación"
    zero=complete & summary.suma_mm.eq(0)
    summary.loc[zero,"estado_registro"]="Cero registrado"
    summary=summary.drop(columns="suma_mm").merge(stations,on="estacion",how="left",
                                                      validate="many_to_one")
    assert summary.latitud.notna().all() and summary.longitud.notna().all()
    return summary


def most_recent_day(daily, stations):
    day=daily.loc[daily.valido,"fecha"].max()
    today=daily.loc[daily.fecha.eq(day),["estacion","valor_mm","codigo","valido"]]
    latest=stations.merge(today,on="estacion",how="left",validate="one_to_one")
    valid=latest.valido.eq(True)
    latest["valor_mm"]=latest.valor_mm.where(valid)
    latest["estado_registro"]="Sin dato válido"
    latest.loc[valid & latest.valor_mm.eq(0),"estado_registro"]="Cero registrado"
    latest.loc[valid & latest.valor_mm.gt(0),"estado_registro"]="Con precipitación"
    latest["fecha"]=day.strftime("%Y-%m-%d")
    return latest,day


def render(summary, latest, day):
    points=gpd.GeoDataFrame(latest,geometry=gpd.points_from_xy(latest.longitud,latest.latitud),
                            crs=4326).to_crs(6372)
    points.to_file(OUT/"estaciones-ultimo-dia.gpkg",layer="estaciones",driver="GPKG",index=False)
    boundary=gpd.read_file(SOURCE/"marco-2025-entidades.zip").to_crs(6372)
    fig=plt.figure(figsize=(8,10),dpi=135,facecolor=PAPER)
    def label(x,y,s,size,color=INK,weight="normal"):
        fig.text(x,y,s,fontsize=size,color=color,weight=weight,va="top")
    label(.061,.951,"30DAYMAPCHALLENGE 2026  /  DÍA 18  /  NULL",10,"#007990","bold")
    label(.057,.908,"¿No llovió o",42,INK,"bold")
    label(.057,.849,"faltó el dato?",42,INK,"bold")
    label(.061,.786,f"Precipitación diaria · México · {day:%d} de diciembre de 2026",12,MUTED)
    ax=fig.add_axes([.055,.363,.89,.409])
    boundary.plot(ax=ax,color="#e7e8dc",edgecolor="#adb7ad",linewidth=.48)
    markers=["o","o","^","x"]
    symbols=[]
    for (status,color),marker in zip(COLORS.items(),markers):
        subset=points[points.estado_registro.eq(status)]
        ax.scatter(subset.geometry.x,subset.geometry.y,s=15 if marker=="x" else 10,
                   c=color,marker=marker,linewidths=.7,zorder=4)
        if status=="Registro incompleto":
            continue
        symbols.append(Line2D([0],[0],color=color,marker=marker,linestyle="none",
                              markersize=5,label=f"{len(subset)}  {status}"))
    ax.set_axis_off()
    fig.legend(handles=symbols,loc="upper left",bbox_to_anchor=(.049,.365),
               ncol=2,frameon=False,labelcolor=INK,fontsize=9,columnspacing=2)
    label(.061,.291,"Once meses de registros · Número de estaciones",11,INK,"bold")
    label(.061,.264,"Azul · Con precipitación   Ocre · Cero   Rosa · Incompleto   Gris · Sin dato",7.8,MUTED)
    chart=fig.add_axes([.087,.114,.839,.131],facecolor=PAPER)
    trend=summary.groupby(["mes","estado_registro"]).size().unstack(fill_value=0)
    bottom=None
    for status,color in COLORS.items():
        values=trend.reindex(columns=[status],fill_value=0)[status].to_numpy()
        chart.bar(MONTHS,values,bottom=bottom,color=color,width=.68)
        bottom=values if bottom is None else bottom+values
    chart.yaxis.set_major_locator(MaxNLocator(nbins=3,integer=True))
    chart.tick_params(axis="both",labelsize=8,length=0,labelcolor=MUTED)
    chart.spines[["top","right","left"]].set_visible(False)
    chart.spines["bottom"].set_color("#bac0b4")
    november=summary.loc[summary.mes.eq(pd.Period(FINAL))]
    gaps=november.estado_registro.isin(["Registro incompleto","Sin dato válido"]).sum()
    label(.061,.077,f"Noviembre · {gaps} de {len(november)} estaciones sin una serie diaria completa.",8,MUTED)
    label(.061,.053,"El cero mensual exige un total publicado para cada día.",8,MUTED)
    label(.061,.031,"Fuente · NOAA NCEI SSOD v2  /  Límites · INEGI, Marco Geoestadístico 2025",8,MUTED)
    for ext in ("png","svg"):
        fig.savefig(ROOT/"maps"/f"dia-18-no-llovio-o-falto-el-dato.{ext}",dpi=135)
    plt.close(fig)
    print(latest.estado_registro.value_counts().to_string())


def main():
    OUT.mkdir(exist_ok=True)
    daily=records()
    stations=daily.sort_values("fecha").drop_duplicates("estacion",keep="last")[
        ["estacion","nombre","latitud","longitud"]]
    assert stations.latitud.between(12,34).all() and stations.longitud.between(-119,-85).all()
    summary=monthly(daily,stations)
    latest,day=most_recent_day(daily,stations)
    summary.to_csv(OUT/"precipitacion-estacion-mes.csv",index=False)
    latest.to_csv(OUT/"precipitacion-ultimo-dia.csv",index=False)
    render(summary,latest,day)
    print(day.date(),len(stations))
    print(summary.loc[summary.mes.eq(pd.Period(FINAL))].estado_registro.value_counts())


if __name__=="__main__":
    main()
