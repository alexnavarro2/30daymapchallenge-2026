"""Recupera los aprovechamientos subterráneos presentes en un HAR de LOCREPDA."""
import argparse
import base64
from collections import Counter
import csv
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

import fiona
from fiona.transform import transform

CAPA = "/ArcGIS/rest/services/REPDA_21/A_Subterráneos_enero_2021/MapServer/0"
TIPOS = {"OID": "int64", "Integer": "int64", "SmallInteger": "int",
         "Double": "float", "Single": "float", "String": "str", "Date": "int64"}


def extraer(har, salida):
    entradas = json.loads(har.read_bytes())["log"]["entries"]
    registros, lotes, cuerpos = {}, [], set()
    metadatos = None
    for entrada in entradas:
        url = urlsplit(entrada["request"]["url"])
        if url.hostname != "sigagis.conagua.gob.mx":
            continue
        ruta = unquote(url.path)
        if ruta not in (CAPA, CAPA + "/query"):
            continue
        contenido = entrada["response"]["content"]
        cuerpo = contenido.get("text")
        if not cuerpo:
            if ruta.endswith("/query"):
                lotes.append({"inicio": entrada["startedDateTime"], "sin_cuerpo": True})
            continue
        if contenido.get("encoding") == "base64":
            cuerpo = base64.b64decode(cuerpo).decode("utf-8")
        huella = sha256(cuerpo.encode()).hexdigest()
        if huella in cuerpos:
            continue
        cuerpos.add(huella)
        datos = json.loads(cuerpo[cuerpo.index("{"):cuerpo.rindex("}") + 1])
        if ruta == CAPA:
            metadatos = datos
            continue
        filas = datos["features"]
        if datos["spatialReference"]["wkid"] not in (102100, 3857):
            raise ValueError("CRS inesperado en el HAR")
        qs = parse_qs(url.query)
        lotes.append({"inicio": entrada["startedDateTime"],
                      "filas": len(filas), "campos_solicitados": qs.get("outFields"),
                      "filtro_espacial": qs.get("geometry"),
                      "limite_indicado": datos.get("exceededTransferLimit")})
        for fila in filas:
            oid = fila["attributes"]["FID"]
            anterior = registros.setdefault(oid, fila)
            if anterior != fila:
                raise ValueError(f"Respuestas incompatibles para FID {oid}")
    if not registros or not metadatos:
        raise ValueError("El HAR carece de registros o metadatos de la capa")
    campos = {campo["name"]: campo["type"].removeprefix("esriFieldType")
              for campo in metadatos["fields"] if campo["type"] != "esriFieldTypeGeometry"}
    propiedades = {nombre: TIPOS[tipo] for nombre, tipo in campos.items()}
    propiedades.update(lon_wgs84="float", lat_wgs84="float")
    esquema = {"geometry": "Point", "properties": propiedades}
    fechas = [campo for campo, tipo in campos.items() if tipo == "Date"]
    rangos = {}
    for campo in fechas:
        valores = [f["attributes"][campo] for f in registros.values()
                   if f["attributes"][campo] is not None]
        rangos[campo] = {"min_utc": fecha(min(valores)) if valores else None,
                         "max_utc": fecha(max(valores)) if valores else None,
                         "nulos": len(registros) - len(valores)}
    salida.mkdir()
    grupos = {"captura": sorted(registros), "sonora": sorted(
        oid for oid, fila in registros.items() if fila["attributes"]["ID_EDO"] == 26)}
    for grupo, ids in grupos.items():
        gpkg = salida / "LOCREPDA_HAR.gpkg"
        tabla = salida / f"subterraneos_{grupo}.csv"
        with (
            fiona.open(gpkg, "w", driver="GPKG", layer=f"subterraneos_{grupo}",
                       schema=esquema, crs="EPSG:4326", FID="gpkg_pk") as capa,
            tabla.open("w", newline="", encoding="utf-8-sig") as archivo,
        ):
            escritor = csv.DictWriter(archivo, fieldnames=list(propiedades))
            escritor.writeheader()
            features = []
            for oid in ids:
                fila = registros[oid]
                attrs = fila["attributes"]
                if attrs.keys() != campos.keys():
                    raise ValueError(f"Campos incompletos para FID {oid}")
                punto = fila.get("geometry")
                geom = None
                lon = lat = None
                if punto and punto.get("x") is not None and punto.get("y") is not None:
                    xs, ys = transform("EPSG:3857", "EPSG:4326", [punto["x"]], [punto["y"]])
                    lon, lat = xs[0], ys[0]
                    geom = {"type": "Point", "coordinates": (lon, lat)}
                attrs = dict(attrs, lon_wgs84=lon, lat_wgs84=lat)
                features.append({"geometry": geom, "properties": attrs})
                escritor.writerow({k: fecha(v) if k in fechas and v is not None else v
                                    for k, v in attrs.items()})
            capa.writerecords(features)
        with fiona.open(gpkg, layer=f"subterraneos_{grupo}") as capa:
            assert capa.crs.to_epsg() == 4326
            assert Counter(f.properties["FID"] for f in capa) == Counter(ids)
        with tabla.open(encoding="utf-8-sig", newline="") as archivo:
            assert Counter(int(f["FID"]) for f in csv.DictReader(archivo)) == Counter(ids)
    informe = {
        "capa": CAPA, "corte_nominal": "2021-01",
        "alcance": "Respuestas de consultas espaciales en el HAR. Cobertura total sin verificar.",
        "licencia": "Sin licencia explícita verificada", "crs_har": 3857, "crs_exportacion": 4326,
        "maxRecordCount": metadatos.get("maxRecordCount"),
        "lotes": lotes, "filas_en_cuerpos_distintos": sum(l.get("filas", 0) for l in lotes),
        "fid_unicos": len(registros), "sonora": len(grupos["sonora"]),
        "fechas": rangos,
    }
    (salida / "validacion.json").write_text(json.dumps(informe, ensure_ascii=False, indent=2))
    print({k: v for k, v in informe.items() if k != "lotes"})


def fecha(valor):
    return datetime.fromtimestamp(valor / 1000, timezone.utc).isoformat(timespec="milliseconds")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("har", type=Path)
    parser.add_argument("salida", type=Path, help="Carpeta nueva para los archivos")
    args = parser.parse_args()
    extraer(args.har, args.salida)
