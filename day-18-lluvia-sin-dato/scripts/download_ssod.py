"""Archive the 2026 Mexican station CSVs listed by NOAA SSOD v2."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import xml.etree.ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://www.ncei.noaa.gov/oa/synoptic-summary-of-the-day"


def fetch(url, **params):
    with requests.Session() as session:
        session.mount("https://", HTTPAdapter(max_retries=Retry(
            total=3, backoff_factor=1, status_forcelist=[429,500,502,503,504])))
        result = session.get(url,params=params,timeout=25)
        result.raise_for_status()
        return result.content


def station(key):
    value=fetch(f"{BASE}/{key}")
    assert value.startswith(b"STATION,Station_name,DATE,")
    return key.rsplit("/",1)[-1], value


def main():
    listing=fetch(BASE, **{"list-type":2,"max-keys":1000,
        "prefix":"v2/access/by-year/2026/csv/SSOD_MX"})
    root=ET.fromstring(listing)
    keys=[n.text for n in root.iter() if n.tag.endswith("}Key")]
    assert keys and next(n.text for n in root.iter() if n.tag.endswith("}IsTruncated"))=="false"
    source=ROOT/"data/source"
    with ThreadPoolExecutor(max_workers=6) as pool:
        with ZipFile(source/"noaa-ssod-v2-2026-mexico.zip","w",compression=ZIP_DEFLATED) as out:
            for index,(name,data) in enumerate(pool.map(station,keys),1):
                out.writestr(name,data)
                if index%20==0 or index==len(keys):
                    print(f"{index}/{len(keys)}",flush=True)
    (source/"noaa-ssod-v2-inventario.xml").write_bytes(listing)


if __name__=="__main__":
    main()
