from pathlib import Path
import csv
import struct
import textwrap
import zipfile
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from matplotlib.patches import Polygon, Rectangle

root = Path(__file__).resolve().parents[1]
with (root / "data/source/presas.csv").open() as f:
    rows = list(csv.DictReader(f))
for row in rows:
    row["llenado_pct"] = float(row["llenado_pct"])
    row["capacidad_hm3"] = float(row["capacidad_hm3"])

# Read polygons and state codes directly from the official shapefile archive.
with zipfile.ZipFile(root / "data/source/marco-2025-entidades.zip") as z:
    shp, dbf = z.read("00ent.shp"), z.read("00ent.dbf")
head, size = struct.unpack_from("<HH", dbf, 8)
codes = [dbf[head+i*size+1:head+i*size+3].decode() for i in range(32)]
states = {}
offset = 100
for code in codes:
    _, words = struct.unpack_from(">ii", shp, offset)
    record = memoryview(shp)[offset+8:offset+8+words*2]
    n_parts, n_points = struct.unpack_from("<ii", record, 36)
    starts = list(struct.unpack_from(f"<{n_parts}i", record, 44)) + [n_points]
    xy = np.frombuffer(record, dtype="<f8", count=n_points*2, offset=44+4*n_parts).reshape(-1,2)
    states[code] = [xy[a:b:3] for a,b in zip(starts,starts[1:]) if b-a >= 12]
    offset += 8 + words*2

bg, ink, muted, water = "#f2f5f2", "#142e3b", "#536a73", "#007e9c"
colors = {"26":"#69aebc","08":"#69aebc","25":"#277d93","10":"#b2c4a5","15":"#bca57b","16":"#bca57b"}
fig = plt.figure(figsize=(10.8,13.5), dpi=100, facecolor=bg)
fig.text(.06,.965,"30 DAY MAP CHALLENGE 2026     /     DÍA 26",fontsize=11,weight="bold",color=water)
fig.text(.055,.919,"México, gota a gota",fontsize=44,weight="bold",color=ink)
fig.text(.06,.885,"El nivel de agua en 36 presas  •  14–17 de diciembre de 2026",fontsize=15,color=muted)
ax=fig.add_axes([.055,.61,.63,.27]); ax.set_aspect("equal"); ax.axis("off")
for code, parts in states.items():
    ax.add_collection(PolyCollection(parts,facecolors=colors.get(code,"#d9e0dc"),edgecolors=bg,linewidths=.32))
ax.autoscale_view()
ax.set_xlim(900000,4100000); ax.set_ylim(100000,2500000)
fig.text(.70,.83,"74,825",fontsize=29,weight="bold",color=ink)
fig.text(.70,.805,"millones de m³",fontsize=13,color=ink)
fig.text(.70,.765,"en 210 principales\npresas del país¹",fontsize=12,color=muted,linespacing=1.35)
fig.text(.70,.723,"36 presas",fontsize=21,weight="bold",color=water)
fig.text(.70,.675,"con cifras individuales\nlocalizadas por entidad",fontsize=11,color=muted,linespacing=1.35)
fig.text(.70,.642,"Gris: sin cobertura individual",fontsize=9,color=muted)

groups = [("Sonora y Chihuahua","17 DIC",.565,"#69aebc"),("Sinaloa","17 DIC",.422,"#277d93"),("Durango","15 DIC",.279,"#b2c4a5"),("Sistema Cutzamala","14 DIC",.136,"#bca57b")]
for group, date, y, color in groups:
    selected = [r for r in rows if r["grupo"]==group]
    fig.text(.063,y+.044,group.upper(),fontsize=13,weight="bold",color=ink)
    fig.text(.94,y+.044,date,fontsize=10,color=muted,ha="right")
    chart=fig.add_axes([.055,y-.065,.89,.098],facecolor=bg)
    chart.set_xlim(0,13); chart.set_ylim(-.52,1.24); chart.axis("off")
    # Graduated cup dimensions preserve legibility across capacities.
    for i,r in enumerate(selected):
        x=i+.5
        pct=r["llenado_pct"]
        capacity = r["capacidad_hm3"]
        scale = .39 if capacity < 100 else .58 if capacity < 500 else .77 if capacity < 1000 else 1.0
        cup=np.array([[x-.37*scale,scale],[x+.37*scale,scale],[x+.28*scale,0],[x-.28*scale,0]])
        outline=Polygon(cup,closed=True,facecolor="#e2e9e6",edgecolor=ink,linewidth=.8)
        chart.add_patch(outline)
        liquid=Rectangle((x-.38*scale,0),.76*scale,scale*min(pct/100,1),facecolor=water,alpha=.88)
        liquid.set_clip_path(outline); chart.add_patch(liquid)
        chart.plot([x-.32*scale,x+.32*scale],[.5*scale,.5*scale],color="#ffffff",lw=.55,alpha=.8)
        chart.text(x,scale+.12,f"{pct:g}%",ha="center",va="center",fontsize=8.4,weight="bold",color=ink)
        label="\n".join(textwrap.wrap(r["presa"],width=12))
        chart.text(x,-.08,label,ha="center",va="top",fontsize=7.4,color=ink,linespacing=1.0)
        chart.text(x,-.39,f"{capacity:,.0f}",ha="center",va="top",fontsize=7.1,color=muted)
    if group=="Sistema Cutzamala":
        chart.text(3.35,.56,"Altura azul = porcentaje de llenado.\nTamaño del vaso = capacidad (hm³), en 4 clases:\n<100 · 100–499 · 500–999 · ≥1,000.\nCifra bajo la presa = capacidad aproximada.",fontsize=10.5,color=muted,va="center",linespacing=1.5)
    fig.add_artist(Rectangle((.055,y+.039),.003,.017,transform=fig.transFigure,facecolor=color,edgecolor="none"))
fig.text(.06,.027,"Fuente: cifras de CONAGUA reproducidas por AgroData Noroeste, Línea Directa, Contacto Hoy y La Jornada.\n¹ Comité Técnico de Operación de Obras Hidráulicas (sesión del 15 dic). Límites: INEGI, Marco Geoestadístico 2025.\nCobertura parcial; capacidades publicadas o estimadas a partir de volumen y porcentaje. Valores >100% en etiquetas.",fontsize=9,color=muted,linespacing=1.4)
(root/"maps").mkdir(exist_ok=True)
fig.savefig(root/"maps/mexico-gota-a-gota.png",dpi=100)
fig.savefig(root/"maps/mexico-gota-a-gota.svg")
print(f"{len(rows)} presas; {len(states)} entidades")
