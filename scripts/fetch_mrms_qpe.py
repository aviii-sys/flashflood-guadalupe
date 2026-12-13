"""Build basin-mean radar-only rainfall CSVs from the public NOAA MRMS archive."""

import argparse
import io
import json
import subprocess
from concurrent.futures import ThreadPoolExecutor
from email.utils import parsedate_to_datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import local

import numpy as np
import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from shapely import contains_xy, make_valid, union_all
from shapely.geometry import shape
from urllib3.util import Retry

from flashflood.radar_rainfall import MIN_RADAR_COVERAGE, RAIN_ZONES

PRODUCT = "RadarOnly_QPE_01H"
PRODUCT_CADENCE = {PRODUCT: 60, "RadarOnly_QPE_15M": 15}
ARCHIVE = "https://noaa-mrms-pds.s3.amazonaws.com/CONUS"
NLDI = "https://api.water.usgs.gov/nldi/linked-data/nwissite"
HTTP = local()


def _get(url: str) -> requests.Response:
    if not hasattr(HTTP, "session"):
        retries = Retry(total=3, backoff_factor=0.5, status_forcelist=(429, 500, 502, 503, 504))
        HTTP.session = requests.Session()
        HTTP.session.mount("https://", HTTPAdapter(max_retries=retries))
    return HTTP.session.get(url, timeout=(10, 45))


def _basin(directory: Path, station: str):
    path = directory / f"basin_{station}.geojson"
    if not path.exists():
        response = _get(f"{NLDI}/USGS-{station}/basin?f=json")
        response.raise_for_status()
        path.write_bytes(response.content)
    basin = json.loads(path.read_text())
    return union_all([make_valid(shape(feature["geometry"])) for feature in basin["features"]])


def _zones(directory: Path) -> tuple:
    basin = _basin(directory, "08167500")
    comfort = _basin(directory, "08167000")
    above = basin.intersection(comfort)
    below = basin.difference(comfort)
    if above.is_empty or below.is_empty or above.area < 0.95 * comfort.area:
        raise ValueError("USGS basin polygons do not define the expected two nested drainage zones")
    return above, below


def _extract(path: Path, stamp: pd.Timestamp, zones: tuple, product: str = PRODUCT) -> dict:
    archive_file = f"/vsigzip/{path.resolve()}"
    metadata = subprocess.run(["gdalinfo", "-json", archive_file], check=True, capture_output=True, text=True)
    raster = json.loads(metadata.stdout)
    band = raster["bands"][0]["metadata"][""]
    if (band["GRIB_UNIT"] != "[mm]" or band["GRIB_ELEMENT"] != product
            or int(band["GRIB_VALID_TIME"]) != int(stamp.timestamp())):
        raise ValueError(f"Unexpected MRMS product, units or valid time at {stamp}")
    west, south, east, north = union_all(zones).bounds
    bounds = [str(coord) for coord in (west - 0.02, north + 0.02, east + 0.02, south - 0.02)]
    cropped = subprocess.run(
        ["gdal_translate", "-q", "-of", "XYZ", "-projwin", *bounds, archive_file, "/vsistdout/"],
        check=True, capture_output=True, text=True,
    )
    lon, lat, rainfall = np.loadtxt(io.StringIO(cropped.stdout), unpack=True)
    valid = np.isfinite(rainfall) & (rainfall >= -0.001)
    weights = np.cos(np.deg2rad(lat))
    row = {}
    for name, zone in zip(RAIN_ZONES, zones, strict=True):
        inside = contains_xy(zone, lon, lat)
        detected = inside & valid
        if not inside.any():
            raise ValueError(f"No radar cells intersect {name} at {stamp}")
        coverage = weights[detected].sum() / weights[inside].sum()
        row[f"{name}_coverage"] = coverage
        row[f"{name}_mm"] = np.average(rainfall[detected].clip(min=0), weights=weights[detected]) if coverage >= MIN_RADAR_COVERAGE else np.nan
    return row


def fetch_frame(stamp: pd.Timestamp, zones: tuple, product: str = PRODUCT) -> dict:
    url = f"{ARCHIVE}/{product}_00.00/{stamp:%Y%m%d}/MRMS_{product}_00.00_{stamp:%Y%m%d-%H%M%S}.grib2.gz"
    response = _get(url)
    row = {"observation_time": stamp, "archive_url": url, "available_time": pd.NaT,
           "archive_status": "missing", "accumulation_minutes": PRODUCT_CADENCE[product]}
    if response.status_code == 404:
        return {**row, **{f"{zone}_{field}": np.nan for zone in RAIN_ZONES for field in ("mm", "coverage")}}
    response.raise_for_status()
    archived = pd.Timestamp(parsedate_to_datetime(response.headers["Last-Modified"]))
    if archived < stamp:
        raise ValueError(f"Archive upload precedes the MRMS valid time at {stamp}")
    with TemporaryDirectory(prefix="mrms_qpe_") as scratch:
        path = Path(scratch) / "frame.grib2.gz"
        path.write_bytes(response.content)
        return {**row, "available_time": archived, "archive_status": "present", **_extract(path, stamp, zones, product)}


def _timestamps(windows: list[str], cadence: int) -> list[pd.Timestamp]:
    step = pd.Timedelta(minutes=cadence)
    timestamps = set()
    for window in windows:
        start, end = pd.to_datetime(window.split("/"), utc=True, format="mixed")
        if end < start or any(stamp != stamp.floor(step) for stamp in (start, end)):
            raise ValueError("Use chronological, cadence-aligned start and end times")
        timestamps.update(pd.date_range(start, end, freq=step))
    return sorted(timestamps)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--window", action="append", required=True, help="Inclusive UTC START/END, repeatable")
    parser.add_argument("--product", choices=PRODUCT_CADENCE, default=PRODUCT)
    parser.add_argument("--cadence-minutes", type=int, choices=(2, 10, 15, 30, 60))
    parser.add_argument("--basin-directory", type=Path, default=Path("data/raw/mrms_radar"))
    parser.add_argument("--workers", type=int, default=5)
    parser.add_argument("--out", type=Path, required=True, help="New CSV for basin rainfall and availability")
    args = parser.parse_args()
    if args.out.exists():
        parser.error(f"Output already exists: {args.out}")
    cadence = args.cadence_minutes or PRODUCT_CADENCE[args.product]
    if args.product == "RadarOnly_QPE_15M" and cadence % 15:
        parser.error("The 15-minute product is published on quarter-hour intervals")
    if args.product == PRODUCT and cadence == 15:
        parser.error("Quarter-hour sampling can request odd minutes unavailable for the two-minute hourly product")
    args.basin_directory.mkdir(parents=True, exist_ok=True)
    zones = _zones(args.basin_directory)
    timestamps = _timestamps(args.window, cadence)
    rows = []
    with ThreadPoolExecutor(max_workers=args.workers) as executor:
        for row in executor.map(lambda stamp: fetch_frame(stamp, zones, args.product), timestamps):
            rows.append(row)
            if len(rows) % 96 == 0 and len(rows) < len(timestamps):
                print(f"Processed {len(rows)} of {len(timestamps)} MRMS frames", flush=True)
    observations = pd.DataFrame(rows)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("x") as output:
        observations.to_csv(output, index=False)
    print(f"Saved {(observations.archive_status == 'present').sum()} of {len(observations)} MRMS frames to {args.out}")


if __name__ == "__main__":
    main()
