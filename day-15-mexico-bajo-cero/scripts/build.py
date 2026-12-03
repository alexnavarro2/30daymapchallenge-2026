"""Create a matched pair of shaded-relief maps, z and −z."""
from pathlib import Path
import csv

import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LightSource
import numpy as np
import rasterio as rio
from rasterio.features import geometry_mask
from rasterio.transform import from_origin, rowcol
from rasterio.warp import Resampling, reproject
from scipy.io import netcdf_file

ROOT = Path(__file__).resolve().parents[1]
CRS = "EPSG:6372"
PIXEL = 2000
NODATA = -99999
PAPER, INK, MUTED = "#f5f0e5", "#192d35", "#4e6265"
REAL, INVERTED = "#a95032", "#187d80"
TRANSECTS = [
    ("A", "Sierra Madre Occidental", (-107.1, 25.4), (-103.7, 25.4)),
    ("B", "Eje Neovolcánico", (-101.1, 19.1), (-96.9, 19.1)),
]


def terrain(states):
    with netcdf_file(ROOT / "data/source/etopo-2022-mexico.nc", mmap=False) as source:
        lat = source.variables["latitude"].data.copy()
        lon = source.variables["longitude"].data.copy() - 360
        z = source.variables["z"].data.astype(np.float32)
    dx, dy = lon[1] - lon[0], lat[1] - lat[0]
    assert dx > 0 and dy > 0 and z.shape == (len(lat), len(lon))
    affine = from_origin(lon[0]-dx/2, lat[-1]+dy/2, dx, dy)
    west, south, east, north = states.total_bounds
    margin = 45000
    width = int(np.ceil((east-west+2*margin)/PIXEL))
    height = int(np.ceil((north-south+2*margin)/PIXEL))
    tf = from_origin(west-margin, north+margin, PIXEL, PIXEL)
    projected = np.full((height, width), NODATA, np.float32)
    reproject(z[::-1], projected, src_transform=affine, src_crs="EPSG:4326", src_nodata=NODATA,
              dst_transform=tf, dst_crs=CRS, dst_nodata=NODATA, resampling=Resampling.bilinear)
    land = geometry_mask(states.geometry, out_shape=projected.shape, transform=tf, invert=True)
    assert np.isfinite(projected[land]).all() and (np.abs(projected[land]) < 9000).all()
    return projected, land, tf


def export_rasters(z, land, transform, out):
    for name, multiplier in [("real", 1), ("invertido", -1)]:
        signal = np.where(land, z*multiplier, NODATA).astype(np.float32)
        with rio.open(out / f"relieve-{name}.tif", "w", driver="GTiff", width=z.shape[1],
                      height=z.shape[0], count=1, dtype="float32", crs=CRS,
                      transform=transform, nodata=NODATA, compress="deflate") as f:
            f.write(signal, 1)
            f.update_tags(fuente="NOAA NCEI ETOPO 2022, 60 arc-second", unidad="m",
                          transformacion="z'=z" if multiplier == 1 else "z'=-z")


def profiles(z, land, tf, out):
    from pyproj import Transformer
    project = Transformer.from_crs(4326, CRS, always_xy=True)
    results = []
    with (out / "perfiles.csv").open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["perfil", "distancia_km", "x_epsg6372", "y_epsg6372", "elevacion_m", "invertida_m"])
        for key, title, begin, end in TRANSECTS:
            a, b = np.array([project.transform(*begin), project.transform(*end)])
            xy = np.linspace(a, b, 210)
            r, c = rowcol(tf, xy[:,0], xy[:,1])
            h = np.where(land[r,c], z[r,c], np.nan)
            dist = np.linalg.norm(xy-a, axis=1)/1000
            assert np.isfinite(h).sum() > 150
            writer.writerows((key, round(d,3), round(x,2), round(y,2),
                              round(float(v),2) if np.isfinite(v) else "",
                              round(float(-v),2) if np.isfinite(v) else "")
                             for d,(x,y),v in zip(dist,xy,h))
            results.append((key,title,xy,dist,h))
    return results


def draw(states, z, land, tf, transects):
    fig = plt.figure(figsize=(8,10), dpi=135, facecolor=PAPER)
    def label(x,y,s,size,color=INK,weight="normal"):
        fig.text(x,y,s,fontsize=size,color=color,weight=weight,va="top")
    label(.055,.96,"30DAYMAPCHALLENGE 2026   /   DÍA 15   /   INSIDE OUT",10,INVERTED,"bold")
    label(.052,.908,"México bajo cero",45,INK,"bold")
    label(.055,.815,"¿Y si las montañas de México se convirtieran en depresiones?",13,MUTED)
    label(.055,.758,"Relieve real",17,REAL,"bold")
    label(.53,.758,"Relieve invertido",17,INVERTED,"bold")
    label(.055,.724,"Elevación del terreno · z",9,MUTED)
    label(.53,.724,"La misma elevación con signo contrario · −z",9,MUTED)

    light = LightSource(azdeg=315, altdeg=30)
    left, bottom, right, top = rio.transform.array_bounds(*z.shape, tf)
    east = left + (np.arange(z.shape[1])+.5)*PIXEL
    north = top - (np.arange(z.shape[0])+.5)*PIXEL
    x_grid, y_grid = np.meshgrid(east/1000, north/1000)
    step = 3
    subset = np.s_[::step, ::step]
    filled = np.where(z == NODATA, 0, z)
    for x, sign, color in [(.015,1,REAL),(.495,-1,INVERTED)]:
        ax = fig.add_axes([x,.345,.49,.385], projection="3d", facecolor=PAPER)
        ax.set_axis_off()
        ax.computed_zorder = False
        ax.set_proj_type("ortho")
        ax.view_init(elev=30, azim=-78)
        ax.set(xlim=(left/1000,right/1000), ylim=(bottom/1000,top/1000), zlim=(-5.5,5.5))
        ax.set_box_aspect((1,.65,.33), zoom=1.15)
        shade = light.hillshade(sign*filled, vert_exag=12, dx=PIXEL, dy=PIXEL)
        tint = np.array(matplotlib.colors.to_rgb("#be8d64" if sign==1 else "#67a5a0"))
        rgb = np.clip(tint[None,None,:]*(.46+shade[:,:,None]*.95),0,1)
        surface = np.where(land, sign*z/1000, np.nan)
        ax.plot_surface(x_grid[subset], y_grid[subset], surface[subset],
                        rstride=1,cstride=1,facecolors=rgb[subset],shade=False,
                        linewidth=0, antialiased=False, zorder=2, rasterized=True)
        for key, _, xy, _, heights in transects:
            ax.plot(xy[:,0]/1000, xy[:,1]/1000, sign*heights/1000+.09,
                    color="#fff6cf", lw=1.25, zorder=4)
            ax.text(xy[-1,0]/1000,xy[-1,1]/1000,sign*heights[-1]/1000+.55,
                    key,color=INK,fontsize=9,weight="bold",zorder=5)
    label(.055,.361,"Misma cámara y escala · Altura exagerada para mostrar el relieve",9,MUTED)
    label(.055,.327,"DOS CORTES DEL RELIEVE",10,MUTED,"bold")
    for i,(key,title,_,dist,h) in enumerate(transects):
        x=.055+i*.475
        label(x,.293,f"{key}  {title}",10,INK,"bold")
        ax=fig.add_axes([x+.025,.122,.39,.135],facecolor=PAPER)
        ax.axhline(0,color="#8b9c95",lw=.65)
        ax.fill_between(dist, 0, h/1000, color=REAL, alpha=.19)
        ax.fill_between(dist, 0, -h/1000, color=INVERTED, alpha=.19)
        ax.plot(dist,h/1000,color=REAL,lw=1.2)
        ax.plot(dist,-h/1000,color=INVERTED,lw=1.2)
        ax.set(xlim=(0,dist.max()),ylim=(-5.5,5.5),yticks=[-5,0,5])
        ax.tick_params(labelsize=7,length=2,colors=MUTED)
        for side in ("right","top"):
            ax.spines[side].set_visible(False)
        ax.set_xlabel("Distancia (km)",fontsize=7,color=MUTED,labelpad=2)
        if i==0:
            ax.set_ylabel("Elevación (km)",fontsize=7,color=MUTED,labelpad=1)
    label(.055,.083,"— Real",8,REAL,"bold")
    label(.153,.083,"— Invertido",8,INVERTED,"bold")
    label(.055,.051,"Elevación: NOAA NCEI, ETOPO 2022 · Límites: INEGI, Marco Geoestadístico 2025.",8,MUTED)
    label(.055,.030,"El relieve invertido es una transformación visual. Los océanos quedan fuera de la inversión.",7.5,MUTED)
    fig.savefig(ROOT/"maps/dia-15-mexico-bajo-cero.png",dpi=135)
    fig.savefig(ROOT/"maps/dia-15-mexico-bajo-cero.svg")
    plt.close(fig)


def main():
    out = ROOT / "data/processed"
    out.mkdir(exist_ok=True)
    (ROOT / "maps").mkdir(exist_ok=True)
    states = gpd.read_file(ROOT/"data/source/marco-2025-entidades.zip").to_crs(CRS)
    assert len(states) == states.CVE_ENT.nunique() == 32
    states.to_file(out / "entidades-epsg6372.gpkg", layer="entidades", index=False)
    z, land, tf = terrain(states)
    export_rasters(z,land,tf,out)
    draw(states,z,land,tf,profiles(z,land,tf,out))


if __name__ == "__main__":
    main()
