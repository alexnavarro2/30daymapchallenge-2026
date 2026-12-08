"""Download state totals and a separate open-license sample for the map."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import unicodedata

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

ROOT = Path(__file__).resolve().parents[1]
API = "https://api.inaturalist.org/v1"
STATES = """Aguascalientes|Baja California|Baja California Sur|Campeche|Coahuila|Colima|Chiapas|Chihuahua|Ciudad de México|Durango|Guanajuato|Guerrero|Hidalgo|Jalisco|Estado de México|Michoacán|Morelos|Nayarit|Nuevo León|Oaxaca|Puebla|Querétaro|Quintana Roo|San Luis Potosí|Sinaloa|Sonora|Tabasco|Tamaulipas|Tlaxcala|Veracruz|Yucatán|Zacatecas""".split("|")
KNOWN = {"Ciudad de México": 59014, "Estado de México": 11168}
FILTERS = {
    "quality_grade": "research", "photos": "true", "geo": "true",
    "d2": "2026-12-07", "created_d2": "2026-12-07",
}


def get(endpoint, **params):
    with requests.Session() as session:
        session.mount("https://", HTTPAdapter(max_retries=Retry(
            total=4, backoff_factor=1, status_forcelist=[429, 500, 502, 503, 504])))
        reply = session.get(f"{API}/{endpoint}", params=params, timeout=55,
                            headers={"User-Agent": "30DayMapChallenge-Mexico-Day16/1.0"})
        reply.raise_for_status()
        return reply.json()


def normalize(s):
    return "".join(c for c in unicodedata.normalize("NFKD", s.casefold())
                   if not unicodedata.combining(c))


def resolve(name):
    if name in KNOWN:
        place = get(f"places/{KNOWN[name]}")["results"][0]
        assert len(place["ancestor_place_ids"]) == 3 and 6793 in place["ancestor_place_ids"]
        return place["id"]
    matches = [p for p in get("places/autocomplete", q=name)["results"]
               if len(p.get("ancestor_place_ids") or []) == 3
               and 6793 in p["ancestor_place_ids"]
               and normalize(p["name"]).startswith(normalize(name))]
    exact = [p for p in matches if normalize(p["name"]) == normalize(name)]
    matches = exact or matches
    if len(matches) != 1:
        raise ValueError((name, [(p["id"],p["name"]) for p in matches]))
    return matches[0]["id"]


def collect(pair):
    code, name = pair
    place_id = resolve(name)
    total = get("observations", place_id=place_id, per_page=0, **FILTERS)["total_results"]
    response = get("observations", place_id=place_id, per_page=200, license="cc0,cc-by",
                   obscuration="none", order_by="observed_on", order="desc", **FILTERS)
    sample = []
    for obs in response["results"]:
        if obs.get("obscured") or obs.get("geoprivacy") in {"obscured","private"}:
            continue
        location = obs.get("geojson")
        if not location or not obs.get("photos") or not obs.get("taxon"):
            continue
        assert obs["license_code"] in {"cc0", "cc-by"} and obs["quality_grade"] == "research"
        photo = obs["photos"][0]
        sample.append(dict(id=obs["id"], usuario=obs["user"]["login"],
                           taxon=obs["taxon"]["name"], fecha=obs["observed_on"],
                           coordenadas=location["coordinates"],
                           licencia_registro=obs["license_code"],
                           licencia_foto=photo.get("license_code"),
                           enlace=f"https://www.inaturalist.org/observations/{obs['id']}"))
    print(code, name, place_id, total, len(sample), flush=True)
    return dict(cve=f"{code:02d}", entidad=name, place_id=place_id,
                observaciones=total, muestra=sample)


def main():
    with ThreadPoolExecutor(max_workers=3) as executor:
        states = list(executor.map(collect, enumerate(STATES, 1)))
    assert len({s["place_id"] for s in states}) == 32 and all(s["muestra"] for s in states)
    (ROOT/"data/source/naturalista.json").write_text(
        json.dumps({"cutoff": FILTERS, "estados": states}, ensure_ascii=False, indent=2)+"\n")


if __name__ == "__main__":
    main()
