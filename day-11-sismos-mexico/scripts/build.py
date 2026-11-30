"""Render the Day 11 map, sonification and portrait video."""
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import wave

import geopandas as gpd
from imageio_ffmpeg import get_ffmpeg_exe, write_frames
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap, BoundaryNorm
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
START = pd.Timestamp("2025-01-01", tz="UTC")
END = pd.Timestamp("2026-01-01", tz="UTC")
DURATION = 30
FPS = 24
RATE = 48000
BG, INK, MUTED = "#101922", "#f3f1e7", "#a6bbb9"
COLORS = ["#ffb071", "#50c9bb", "#baa8ff"]
MONTHS = "ENE FEB MAR ABR MAY JUN JUL AGO SEP OCT NOV DIC".split()
FIGSIZE = (8, 10)


def load():
    raw = pd.read_csv(ROOT / "data/source/usgs-2025.csv", parse_dates=["time"])
    assert raw.id.is_unique and raw.time.ge(START).all() and raw.time.lt(END).all()
    assert raw.mag.ge(4).all() and raw.depth.notna().all()
    assert raw.longitude.between(-119, -86).all() and raw.latitude.between(14, 33).all()
    assert raw[["net", "magSource", "locationSource"]].eq("us").all().all()
    raw = raw.sort_values("time")
    raw["segundo"] = (raw.time - START).dt.total_seconds() / (END - START).total_seconds() * DURATION
    classes = np.digitize(raw.depth, [35, 70])
    raw["profundidad_clase"] = np.array(["<35 km", "35–<70 km", "70 km o más"])[classes]
    raw["frecuencia_hz"] = np.interp(raw.depth, [0, 300], [920, 170])
    return raw, classes


def sound(events, destination):
    track = np.zeros(RATE * DURATION)
    for event in events.itertuples():
        offset = round(event.segundo * RATE)
        samples = min(round(RATE * .13), len(track) - offset)
        t = np.arange(samples) / RATE
        attack = np.minimum(t / .008, 1)
        envelope = attack * np.square(1 - t / .13)
        amplitude = .34 + .17 * min(max(event.mag - 4, 0), 2.5)
        tone = np.sin(2 * np.pi * event.frecuencia_hz * t)
        track[offset:offset + samples] += amplitude * envelope * tone
    peak = np.max(np.abs(track))
    assert peak > 0
    track *= .82 / peak
    with wave.open(str(destination), "wb") as wav:
        wav.setparams((1, 2, RATE, len(track), "NONE", "not compressed"))
        wav.writeframes(np.round(track * 32767).astype("<i2").tobytes())


def layout(events, borders, dpi):
    fig = plt.figure(figsize=FIGSIZE, dpi=dpi, facecolor=BG)

    def label(x, y, value, size, color=INK, weight="normal"):
        return fig.text(x, y, value, color=color, fontsize=size, weight=weight, va="top")

    label(.06, .958, "30DAYMAPCHALLENGE 2026  /  DÍA 11  /  SONIDO", 11, COLORS[0], "bold")
    label(.057, .91, "México en 30 segundos", 32, INK, "bold")
    label(.057, .852, "de sismos", 32, INK, "bold")
    label(.06, .777, f"{len(events)} epicentros · Magnitud 4 o mayor · Enero–diciembre de 2025", 11, MUTED)
    ax = fig.add_axes([.045, .38, .91, .379])
    ax.set_axis_off()
    simplified = borders.set_geometry(borders.geometry.simplify(.005, preserve_topology=True))
    simplified.plot(ax=ax, color="#223740", edgecolor="#43606a", linewidth=.5)
    ax.set_xlim(-119.3, -85.5)
    ax.set_ylim(13.4, 33.3)
    ax.set_aspect(1 / np.cos(np.deg2rad(24)))
    for lon, lat, name in [(-116.5, 17.3, "OCÉANO PACÍFICO"), (-94.3, 25, "GOLFO\nDE MÉXICO")]:
        ax.text(lon, lat, name, color="#64828d", size=7, ha="center", va="center")
    ax.text(-102, 24.8, "MÉXICO", color=MUTED, size=8, ha="center", weight="bold")

    label(.06, .365, "PROFUNDIDAD", 10, MUTED, "bold")
    for x, value, color in zip([.06, .34, .66], ["●  Menos de 35 km", "●  35 a <70 km", "●  70 km o más"], COLORS):
        label(x, .334, value, 10, color, "bold")
    label(.06, .294, "Tono agudo cerca de la superficie · Tono grave a mayor profundidad", 9, MUTED)
    label(.06, .267, "El tamaño del punto y la intensidad del pulso aumentan con la magnitud.", 9, MUTED)
    label(.06, .087, "Fuente: USGS Earthquake Catalog · Límites: INEGI, Marco Geoestadístico 2025.", 8.5, MUTED)
    label(.06, .060, "México y alrededores · Tiempo UTC · Audio sintetizado a partir de los datos", 8.4, MUTED)
    return fig, ax, label


def plot_events(ax, data, classes, alpha=.78):
    return ax.scatter(data.longitude, data.latitude, c=classes,
                      cmap=ListedColormap(COLORS), norm=BoundaryNorm([-.5, .5, 1.5, 2.5], 3),
                      s=9 * np.square(data.mag - 3), alpha=alpha, edgecolors=BG,
                      linewidths=.45, zorder=5)


def render(events, classes, borders, out):
    monthly = events.groupby(events.time.dt.month).size().reindex(range(1, 13), fill_value=0)
    peak = events.loc[events.mag.idxmax()]
    fig, ax, label = layout(events, borders, 135)
    plot_events(ax, events, classes)
    ax.annotate(f"M {peak.mag:.1f} · {peak.time.day} {MONTHS[peak.time.month - 1]}", (peak.longitude, peak.latitude),
                xytext=(-112.5, 17), color=INK, fontsize=8,
                arrowprops={"arrowstyle": "-", "color": INK, "lw": .7}, zorder=8)
    label(.06, .223, "EVENTOS POR MES", 10, MUTED, "bold")
    bars = fig.add_axes([.062, .126, .875, .064])
    bars.set_facecolor(BG)
    bars.bar(range(12), monthly, color="#69b4ac", width=.65)
    bars.set_xticks(range(12), MONTHS, color=MUTED, fontsize=6.8)
    bars.set_yticks([])
    bars.tick_params(length=0)
    bars.spines[:].set_visible(False)
    fig.savefig(out / "dia-11-mexico-en-30-segundos.png", dpi=135)
    fig.savefig(out / "dia-11-mexico-en-30-segundos.svg")
    plt.close(fig)

    fig, ax, label = layout(events, borders, 90)
    label(.06, .219, "365 DÍAS EN 30 SEGUNDOS", 10, MUTED, "bold")
    date = label(.06, .187, "", 19, INK, "bold")
    line = fig.add_axes([.06, .123, .88, .007])
    line.set_xlim(0, DURATION)
    line.set_ylim(0, 1)
    line.set_axis_off()
    line.axhspan(0, 1, color="#314550")
    progress = line.barh(.5, 0, height=1, color=COLORS[0], align="center")[0]
    scatter = plot_events(ax, events.iloc[:0], classes[:0])
    current = ax.scatter([], [], s=[], facecolors="none", linewidths=.8, zorder=7)
    fig.canvas.draw()
    canvas = fig.canvas
    background = canvas.copy_from_bbox(fig.bbox)
    seconds = events.segundo.to_numpy()
    coords = events[["longitude", "latitude"]].to_numpy()
    sizes = 9 * np.square(events.mag.to_numpy() - 3)
    rgba = np.array([matplotlib.colors.to_rgba(COLORS[i]) for i in classes])
    with TemporaryDirectory() as tmp:
        silent = Path(tmp) / "silent.mp4"
        writer = write_frames(str(silent), canvas.get_width_height(), fps=FPS,
                              codec="libx264", quality=8, macro_block_size=2,
                              output_params=["-movflags", "+faststart"])
        writer.send(None)
        try:
            for frame in range(FPS * DURATION):
                elapsed = (frame + 1) / FPS
                end = np.searchsorted(seconds, elapsed, side="right")
                first = np.searchsorted(seconds, elapsed - .26)
                scatter.set_offsets(coords[:end])
                scatter.set_sizes(sizes[:end])
                scatter.set_array(classes[:end])
                current.set_offsets(coords[first:end])
                current.set_sizes(sizes[first:end] * 2.4)
                current.set_edgecolors(rgba[first:end])
                clock = min(START + (END - START) * (elapsed / DURATION), END - pd.Timedelta(seconds=1))
                date.set_text(f"{clock.day:02} {MONTHS[clock.month - 1]}    ·    {end}/{len(events)}")
                progress.set_width(elapsed)
                canvas.restore_region(background)
                ax.draw_artist(scatter)
                ax.draw_artist(current)
                fig.draw_artist(date)
                line.draw_artist(progress)
                writer.send(np.asarray(canvas.buffer_rgba())[..., :3].copy())
        finally:
            writer.close()
        subprocess.run([get_ffmpeg_exe(), "-loglevel", "error", "-y", "-i", str(silent),
                        "-i", str(out / "dia-11-sonificacion.wav"), "-c:v", "copy", "-c:a", "aac",
                        "-b:a", "160k", "-movflags", "+faststart",
                        str(out / "dia-11-mexico-en-30-segundos.mp4")], check=True)
    plt.close(fig)


def main():
    out = ROOT / "maps"
    data = ROOT / "data/processed"
    out.mkdir(exist_ok=True)
    data.mkdir(exist_ok=True)
    events, classes = load()
    borders = gpd.read_file(ROOT / "data/source/marco-2025-entidades.zip").to_crs(4326)
    assert borders.CVE_ENT.nunique() == 32
    geography = gpd.GeoDataFrame(events, geometry=gpd.points_from_xy(events.longitude, events.latitude), crs=4326)
    events.to_csv(data / "epicentros.csv", index=False)
    with TemporaryDirectory(dir=data) as staging:
        filename = Path(staging) / "epicentros-2025.gpkg"
        geography.to_file(filename, layer="epicentros", driver="GPKG")
        borders.to_file(filename, layer="entidades", driver="GPKG", mode="a")
        filename.replace(data / filename.name)
    geography.to_file(data / "epicentros-2025.geojson", driver="GeoJSON")
    sound(events, out / "dia-11-sonificacion.wav")
    render(events, classes, borders, out)


if __name__ == "__main__":
    main()
