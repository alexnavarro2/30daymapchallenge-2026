"""Fetch the vivienda table from each of INEGI’s 32 official ZIP archives."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory, TemporaryFile
from zipfile import BadZipFile, ZipFile, is_zipfile


BASE = "https://www.inegi.org.mx/contenidos/programas/eic/2025/microdatos"


def fetch_range(url, byte_range, headers, body):
    subprocess.run(["curl", "--fail", "--location", "--silent", "--show-error",
                    "--max-time", "360", "--range", byte_range, "--dump-header",
                    str(headers), "--output", str(body), url], check=True)
    for line in headers.read_text(encoding="latin-1").splitlines():
        if line.lower().startswith("content-range: bytes "):
            return int(line.split()[2].split("-")[0])
    return 0


def fetch_viviendas(url, member, temporary):
    with TemporaryDirectory() as directory, TemporaryFile() as source:
        headers = Path(directory) / "headers"
        body = Path(directory) / "range"
        offset = fetch_range(url, "-65536", headers, body)
        source.seek(offset)
        with body.open("rb") as received:
            shutil.copyfileobj(received, source)
        if offset:
            with ZipFile(source) as zipped:
                entry = zipped.getinfo(member)
            start = entry.header_offset
            end = start + entry.compress_size + 1023
            offset = fetch_range(url, f"{start}-{end}", headers, body)
            source.seek(offset)
            with body.open("rb") as received:
                shutil.copyfileobj(received, source)
        with ZipFile(source) as zipped, ZipFile(temporary, "w", compression=8) as output:
            with zipped.open(member) as incoming, output.open(member, "w") as outgoing:
                shutil.copyfileobj(incoming, outgoing)


def download(code, destination):
    archive = destination / f"{code}.zip"
    member = f"viviendas{code}.csv"
    if is_zipfile(archive):
        with ZipFile(archive) as zipped:
            if member in zipped.namelist():
                return
    temporary = archive.with_suffix(".part")
    url = f"{BASE}/eic2025_micro_{code}_csv.zip"
    for attempt in range(3):
        try:
            fetch_viviendas(url, member, temporary)
            temporary.replace(archive)
            print(f"{code}: {url}", flush=True)
            return
        except (OSError, ValueError, EOFError, BadZipFile, KeyError, subprocess.CalledProcessError) as error:
            if attempt == 2:
                raise RuntimeError(f"Error al descargar {url}") from error


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destino", type=Path)
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args()
    args.destino.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        list(pool.map(lambda i: download(f"{i:02}", args.destino), range(1, 33)))


if __name__ == "__main__":
    main()
