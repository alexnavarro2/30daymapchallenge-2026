"""Create the poster and a portrait video from the Blender render."""
from pathlib import Path
import json
import subprocess
from PIL import Image, ImageDraw, ImageFont, ImageOps
from matplotlib import font_manager
import imageio_ffmpeg

root=Path(__file__).resolve().parents[1]
maps=root/"maps"
audit=json.loads((root/"data/processed/auditoria.json").read_text())
ffmpeg=imageio_ffmpeg.get_ffmpeg_exe()
def invoke(args):
    subprocess.run([ffmpeg,"-hide_banner","-loglevel","error","-y",*args],check=True)
invoke(["-ss","3.73","-i",str(maps/"escena-domino.mp4"),"-frames:v","1",str(maps/"detalle-centro.png")])
scene=Image.open(maps/"escena-inicial.png").convert("RGB")
detail=Image.open(maps/"detalle-centro.png").convert("RGB")
bg=(53,65,74)
light=(239,242,234); secondary=(180,204,204); accent=(245,189,106)
colors=[(112,163,167),(135,194,191),(188,220,201),(245,189,106),(239,118,78)]
def font(size,bold=False):
    path=font_manager.findfont(font_manager.FontProperties(family="DejaVu Sans",weight="bold" if bold else "regular"))
    return ImageFont.truetype(path,size)
def text(draw,x,y,value,size,fill=light,bold=False):
    draw.text((x,y),value,font=font(size,bold),fill=fill,anchor="lt")
def header(draw):
    text(draw,56,45,"30 DAY MAP CHALLENGE 2026   /   DÍA 27   ·   NUEVA HERRAMIENTA",19,secondary,True)
    text(draw,53,85,"México en piezas de dominó",57,light,True)
    text(draw,56,160,"2,478 fichas  ·  130.4 millones de personas",27,accent,True)
    text(draw,56,204,"Cada ficha representa un municipio o una demarcación territorial.",21,secondary)
def legend(draw,y):
    text(draw,56,y,"POBLACIÓN ESTIMADA EN CADA MUNICIPIO",17,secondary,True)
    intervals=["<10 mil","10–49 mil","50–199 mil","200–999 mil","≥1 millón"]
    for i,(color,label) in enumerate(zip(colors,intervals)):
        x=56+i*200
        draw.rounded_rectangle((x,y+35,x+31,y+64),radius=4,fill=color)
        text(draw,x+40,y+37,label,17,light)
def footer(draw):
    text(draw,56,1270,"Fuente: INEGI · Encuesta Intercensal 2025 y Marco Geoestadístico 2025.",17,secondary)
    text(draw,56,1296,"Población en viviendas particulares habitadas · Escena esquemática · Blender 4.5 LTS",16,secondary)
def top3(draw,x,y):
    text(draw,x,y,"LAS FICHAS MÁS ALTAS",17,secondary,True)
    for i,row in enumerate(audit["top5"][:3]):
        yy=y+36+i*73
        text(draw,x,yy,f"{i+1:02}  {row['NOM_MUN']}",22,light,True)
        text(draw,x+40,yy+30,f"{row['POBTOT']:,} habitantes",18,accent)
poster=Image.new("RGB",(1080,1350),bg)
poster.paste(scene.crop((0,170,1080,675)),(0,239))
draw=ImageDraw.Draw(poster)
header(draw)
draw.line((56,753,1024,753),fill=(105,129,134),width=1)
text(draw,56,773,"ACERCAMIENTO A LA REGIÓN CENTRAL",17,secondary,True)
panel=ImageOps.fit(detail,(570,340),method=Image.Resampling.LANCZOS)
poster.paste(panel,(56,808))
draw=ImageDraw.Draw(poster)
top3(draw,655,773)
text(draw,655,1040,"Altura en escala de raíz",19,light)
text(draw,655,1067,"cuadrada de la población.",19,light)
legend(draw,1165)
footer(draw)
poster.save(maps/"dia-27-mexico-domino.png")
# The full view and zoom are both part of the actual Blender animation.
video_canvas=Image.new("RGB",(1080,1350),bg)
draw=ImageDraw.Draw(video_canvas)
header(draw)
text(draw,56,1102,"La caída sigue un recorrido esquemático de oeste a este.",21,light)
text(draw,56,1133,"Altura en escala de raíz cuadrada de la población.",21,secondary)
legend(draw,1180)
footer(draw)
video_canvas.save(maps/"marco-video.png")
invoke(["-loop","1","-framerate","12","-i",str(maps/"marco-video.png"),"-i",str(maps/"escena-domino.mp4"),"-filter_complex","[0:v][1:v]overlay=0:240:shortest=1[v]","-map","[v]","-c:v","libx264","-crf","18","-pix_fmt","yuv420p","-movflags","+faststart","-r","24",str(maps/"dia-27-mexico-domino.mp4")])
print("Poster 1080×1350 y video vertical preparados.")
