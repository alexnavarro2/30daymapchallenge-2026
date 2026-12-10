"""Download 2026 seasonal CORe wind composites from NOAA PSL WRIT."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import re
import requests

ROOT=Path(__file__).resolve().parents[1]/"data/source"
BASE="https://psl.noaa.gov"
TOOL="/cgi-bin/data/atmoswrit/map.proc.pl"
PERIODS={"jun-ago":(5,7),"sep-nov":(8,10)}
VARS={"u":"10m Zonal Wind","v":"10m Meridional Wind"}


def download(job):
    season,component=job
    start,end=PERIODS[season]
    params=dict(dataset1="CORe",var=VARS[component],iy=2026,fmonth=start,fmonth2=end,
                type=0,xlat1=12,xlat2=34,xlon1=240,xlon2=276)
    form=requests.get(BASE+TOOL,params=params,timeout=75)
    form.raise_for_status()
    assert all(str(202601+n) in form.text for n in range(start,end+1))
    href=re.search(r'href="(/tmp/[^"]+\.nc)"',form.text).group(1)
    data=requests.get(BASE+href,timeout=60)
    data.raise_for_status()
    name=f"core-2026-{season}-{component}.nc"
    (ROOT/name).write_bytes(data.content)
    print(name,len(data.content),flush=True)
    return name,form.url


if __name__=="__main__":
    with ThreadPoolExecutor(max_workers=4) as pool:
        sources=dict(pool.map(download,[(p,c) for p in PERIODS for c in VARS]))
    (ROOT/"core-consultas.json").write_text(json.dumps(sources,indent=2)+"\n")
