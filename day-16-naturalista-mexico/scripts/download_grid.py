"""Archive the national iNaturalist observation grid at zoom 6."""
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from pathlib import Path
import json

from PIL import Image
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from download import API, FILTERS

ROOT = Path(__file__).resolve().parents[1]
ZOOM = 6
X0, X1, Y0, Y1 = 10, 17, 25, 30
PARAMS = {**FILTERS, "place_id": 6793, "color": "#107e64"}


def tile(position):
    x, y = position
    with requests.Session() as session:
        session.mount("https://", HTTPAdapter(max_retries=Retry(
            total=4, backoff_factor=1, status_forcelist=[429, 500, 502, 503, 504])))
        response = session.get(f"{API}/grid/{ZOOM}/{x}/{y}.png", params=PARAMS,
                               timeout=50, headers={"User-Agent": "30DayMapChallenge-Mexico-Day16/1.0"})
        response.raise_for_status()
    image = Image.open(BytesIO(response.content)).convert("RGBA")
    assert image.width == image.height
    image = image.resize((256, 256), Image.Resampling.NEAREST)
    return x, y, image


def main():
    grid = Image.new("RGBA", ((X1-X0+1)*256, (Y1-Y0+1)*256))
    positions = [(x,y) for x in range(X0,X1+1) for y in range(Y0,Y1+1)]
    with ThreadPoolExecutor(max_workers=3) as executor:
        for x,y,image in executor.map(tile, positions):
            grid.paste(image, ((x-X0)*256,(y-Y0)*256))
    assert grid.getchannel("A").getbbox()
    source = ROOT/"data/source"
    grid.save(source/"naturalista-cuadricula.png")
    half = 20037508.342789244
    width = 2*half/(2**ZOOM)
    extent = [-half+X0*width, -half+(X1+1)*width, half-(Y1+1)*width, half-Y0*width]
    (source/"naturalista-cuadricula.json").write_text(json.dumps(
        dict(crs="EPSG:3857", extent=extent, zoom=ZOOM, tiles=len(positions),
             endpoint=f"{API}/grid/{{z}}/{{x}}/{{y}}.png", filters=PARAMS), indent=2)+"\n")


if __name__ == "__main__":
    main()
