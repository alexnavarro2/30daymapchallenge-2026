"""Map nighttime radiance in federal protected areas of Mexico."""
import argparse
from pathlib import Path

import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, LogNorm
import numpy as np
import pandas as pd
import rasterio as rio
from rasterio.enums import Resampling
from rasterio.features import geometry_mask, geometry_window
from rasterio.transform import from_bounds as raster_transform
from rasterio.windows import from_bounds
from shapely.geometry import box, mapping

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT/"data/source"
PROCESSED = ROOT/"data/processed"
CROP = SOURCE/"viirs-2025-mexico.tif"
EXTENT = (-119, 11.5, -85, 34)
PAPER, INK, MUTED, LINE = "#080e1a", "#f8eacc", "#aebaca", "#70dbd0"
CAMP = LinearSegmentedColormap.from_list("radiance", ["#111d34","#503b6f","#c57561","#ffe3a3","#fff6da"])
NORM = LogNorm(vmin=.08, vmax=50)


def crop(source):
    with rio.open(source) as data:
        assert data.crs.to_epsg()==4326
        assert "2025" in data.tags()["TIFFTAG_DOCUMENTNAME"]
        window = from_bounds(*EXTENT, transform=data.transform).round_offsets().round_lengths()
        values = data.read(1, window=window)
        profile = data.profile.copy()
        profile.update(width=values.shape[1],height=values.shape[0],
                       transform=data.window_transform(window),compress="deflate")
        with rio.open(CROP,"w",**profile) as output:
            output.write(values,1)
            output.update_tags(**data.tags())


def summarize(areas, land, data):
    records=[]
    for item in areas.itertuples():
        record={"ID_ANP":item.ID_ANP,"NOMBRE":item.NOMBRE,"celdas":0,
                "pct_sin_senal":np.nan,"pct_con_senal":np.nan,"radiancia_media":np.nan}
        geometry=item.geometry.intersection(land)
        if not geometry.is_empty and geometry.area > 0:
            window=geometry_window(data,[mapping(geometry)])
            values=data.read(1, window=window, masked=True).filled(np.nan)
            transform=data.window_transform(window)
            valid=geometry_mask([mapping(geometry)], out_shape=values.shape, transform=transform,
                                invert=True) & np.isfinite(values) & (values>=0)
            n=int(valid.sum())
            if n:
                rows=np.nonzero(valid)[0]
                area_weights=np.cos(np.radians(transform.f+(rows+.5)*transform.e))
                radiance=values[valid]
                lit=100*np.average(radiance>0,weights=area_weights)
                record.update(celdas=n,pct_sin_senal=100-lit,pct_con_senal=lit,
                              radiancia_media=np.average(radiance,weights=area_weights))
        records.append(record)
    return pd.DataFrame(records)


def panel(ax, data, boundary, areas, extent, maximum_width, national_land=None):
    left,bottom,right,top=extent
    win=from_bounds(*extent, transform=data.transform)
    factor=min(1,maximum_width/win.width)
    read=data.read(1,window=win,out_shape=(int(win.height*factor),int(win.width*factor)),
                   masked=True,resampling=Resampling.average)
    values=np.ma.masked_where(read<=0, read)
    ax.set_facecolor(PAPER)
    boundary.plot(ax=ax,color="#121e31",edgecolor="#30425d",linewidth=.3,zorder=1)
    opacity = 1.0
    if national_land is not None:
        transform = raster_transform(*extent, width=values.shape[1], height=values.shape[0])
        inside = geometry_mask([mapping(national_land)], out_shape=values.shape,
                               transform=transform, invert=True)
        opacity = np.where(inside, 1.0, .19)
    ax.imshow(values,extent=(left,right,bottom,top),cmap=CAMP,norm=NORM,
              alpha=opacity,interpolation="bilinear",zorder=2)
    areas.boundary.plot(ax=ax,color=LINE,linewidth=.38,alpha=.85,zorder=3)
    ax.set(xlim=(left,right),ylim=(bottom,top),aspect=1/np.cos(np.radians((bottom+top)/2)))
    ax.set_axis_off()


def main():
    args=argparse.ArgumentParser()
    args.add_argument("--global-raster", type=Path)
    options=args.parse_args()
    if options.global_raster:
        crop(options.global_raster)
    PROCESSED.mkdir(exist_ok=True)
    maps=ROOT/"maps"
    maps.mkdir(exist_ok=True)
    areas=gpd.read_file(SOURCE/"conanp-202606.zip").to_crs(4326)
    assert len(areas)==areas.ID_ANP.nunique()==232
    areas.geometry=areas.geometry.make_valid()
    boundary=gpd.read_file(SOURCE/"marco-2025-entidades.zip").to_crs(4326)
    assert len(boundary)==32
    land=boundary.geometry.make_valid().union_all()
    with rio.open(CROP) as data:
        stats=summarize(areas,land,data)
        stats.to_csv(PROCESSED/"radiancia-por-anp.csv",index=False)
        areas.merge(stats.drop(columns="NOMBRE"),on="ID_ANP",validate="one_to_one").to_file(
            PROCESSED/"anp-radiancia-2025.gpkg",layer="anp",driver="GPKG",index=False)

        fig=plt.figure(figsize=(8,10),dpi=135,facecolor=PAPER)
        def label(x,y,s,size,weight="normal",color=INK):
            fig.text(x,y,s,fontsize=size,weight=weight,color=color,va="top")
        label(.055,.957,"30DAYMAPCHALLENGE 2026   /   DÍA 17   /   LUZ Y OSCURIDAD",9,"bold",LINE)
        label(.053,.910,"¿Dónde termina",37,"bold")
        label(.053,.854,"el resplandor?",37,"bold")
        label(.056,.787,"Radiancia nocturna y áreas naturales protegidas de México",11,color=MUTED)
        main_ax=fig.add_axes([.045,.315,.91,.452])
        panel(main_ax,data,boundary,areas,EXTENT,1800,national_land=land)
        examples=[
            ("A", "Cumbres de Monterrey", "Cumbres de Monterrey",(-101.15,24.95,-99.75,25.95),(-100.32,25.73)),
            ("B", "El Pinacate", "Pinacate",(-114.95,31.1,-113.05,32.45),(-113.72,31.86)),
        ]
        for index,(letter,title,pattern,bounds,mark) in enumerate(examples):
            match=areas[areas.NOMBRE.str.contains(pattern,case=False,regex=False)]
            assert len(match)==1
            row=stats.loc[stats.ID_ANP==match.ID_ANP.iloc[0]].iloc[0]
            x=.055+index*.472
            label(x,.286,f"{letter}  {title}",11,"bold")
            mini=fig.add_axes([x,.111,.419,.151])
            region=box(*bounds)
            panel(mini,data,boundary[boundary.intersects(region)],match,bounds,760)
            label(x,.103,f'{row.pct_sin_senal:.1f}% sin señal detectada',9,"bold",LINE)
            main_ax.annotate(letter, mark, xytext=(3,4), textcoords="offset points",
                             color=INK,weight="bold",fontsize=8,zorder=4)
        label(.055,.322,"Verde agua · Áreas protegidas     Dorado · Mayor radiancia",8,color=MUTED)
        label(.055,.061,"VIIRS 2025 · EOG, Payne Institute   |   Límites de ANP · CONANP, junio 2026",7.8,color=MUTED)
        label(.055,.041,"Porcentajes sobre la porción terrestre · Límites estatales · INEGI 2025",7.8,color=MUTED)
        for ext in ("png","svg"):
            fig.savefig(maps/f"dia-17-donde-termina-el-resplandor.{ext}",dpi=135)
        plt.close(fig)
    print(stats.celdas.gt(0).sum(), "ANP con celdas terrestres válidas")
    print(stats[stats.NOMBRE.str.contains("Monterrey|Pinacate",case=False)].to_string(index=False))


if __name__=="__main__":
    main()
