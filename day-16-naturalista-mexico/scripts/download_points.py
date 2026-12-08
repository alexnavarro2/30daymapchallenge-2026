"""Read public iNaturalist metadata in chunks, without storing the global archive."""
import gzip
from io import BytesIO
import json
import math
from pathlib import Path
from zipfile import ZipFile

import pandas as pd
from pyproj import Transformer
import requests
import shapefile
from shapely import contains_xy, prepare, union_all
from shapely.geometry import shape
from shapely.ops import transform

ROOT = Path(__file__).resolve().parents[1]
URL = "https://inaturalist-open-data.s3.amazonaws.com/observations.csv.gz"


def boundary():
    with ZipFile(ROOT/"data/source/marco-2025-entidades.zip") as source:
        reader = shapefile.Reader(shp=BytesIO(source.read("00ent.shp")))
        result = union_all([shape(item.__geo_interface__).buffer(0) for item in reader.shapes()])
    geographic = transform(Transformer.from_crs(6372,4326,always_xy=True).transform, result)
    prepare(geographic)
    return geographic


def main():
    source = ROOT/"data/source"
    states = json.loads((source/"naturalista.json").read_text())["estados"]
    baseline = sum(state["observaciones"] for state in states)
    target = math.ceil(baseline / 10)
    mexico = boundary()
    west,south,east,north = mexico.bounds
    output = source/"naturalista-puntos.csv.gz"
    partial = source/"naturalista-puntos.partial.gz"
    seen = set()
    columns = ["observation_uuid", "latitude", "longitude", "quality_grade", "observed_on"]
    with requests.get(URL, stream=True, timeout=(15,120)) as response:
        response.raise_for_status()
        last_modified = response.headers["Last-Modified"]
        chunks = pd.read_csv(response.raw, compression="gzip", sep="\t", usecols=columns,
                             dtype={"observed_on":"string"}, chunksize=750_000)
        with gzip.open(partial,"wt") as file:
            file.write("observation_uuid,latitude,longitude,observed_on\n")
            for index,chunk in enumerate(chunks,1):
                candidates = chunk.loc[
                    chunk.longitude.between(west,east) & chunk.latitude.between(south,north)
                    & chunk.quality_grade.eq("research") & chunk.observed_on.le("2026-12-07")
                ].drop(columns="quality_grade").drop_duplicates("observation_uuid")
                inside = candidates.loc[contains_xy(mexico,candidates.longitude,candidates.latitude)]
                unique = inside.loc[~inside.observation_uuid.isin(seen)].head(target-len(seen))
                unique.to_csv(file,index=False,header=False)
                seen.update(unique.observation_uuid)
                if index % 5 == 0 or len(seen) == target:
                    print(f"{len(seen):,}/{target:,} points after {index} chunks",flush=True)
                if len(seen) == target:
                    break
    assert len(seen) == target
    partial.replace(output)
    (source/"naturalista-puntos.json").write_text(json.dumps(dict(
        source=URL, archive_last_modified=last_modified, baseline_state_total=baseline,
        count=len(seen), method="first unique qualifying records in archive order",
        boundary="INEGI, Marco Geoestadístico 2025"),indent=2)+"\n")


if __name__ == "__main__":
    main()
