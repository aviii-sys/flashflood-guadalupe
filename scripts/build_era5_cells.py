"""Build data/raw/meta/era5_cells.csv: the ERA5 0.25-degree cells that overlap the USGS NLDI basin of 08167500, with the overlap area
as the basin-averaging weight (used by fetch_openmeteo.py --dataset precip and data.load_rain_hourly).

The original file was lost with the ignored data folder and no script recreated it; this rebuilds it from data/raw/meta/basin.geojson
(fetch_meta.py). Cells are centred on multiples of 0.25 degree (the grid Open-Meteo serves for ERA5); overlap areas are computed in the
CONUS Albers equal-area projection (EPSG:5070). Coordinates are written the way the original files were (Python float text, e.g. 30.0, -99.25),
because fetch_openmeteo.py names the per-cell folders after them.

Cells overlapping the basin by less than --min-area-km2 (default 1 km2) are edge slivers and are dropped: the rebuilt grid has one such cell
(29.75,-98.25, 0.45 km2, 0.01% of the weight) that the original list did not include.

Check against Phase 0: 13 cells, the 4 largest-weight cells hold about 68% of the weight, and the cell list equals the one in
reports/phase0/tables/rain_spatial_by_cell_selected_years.csv (the script stops if it does not).
Usage: python scripts/build_era5_cells.py [--res 0.25 --out data/raw/meta/era5_cells.csv]
"""
import argparse
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
import shapely
from pyproj import Transformer
from shapely.geometry import box, shape
from shapely.ops import unary_union

PHASE0_CELLS = Path("reports/phase0/tables/rain_spatial_by_cell_selected_years.csv")


def basin_polygon(path: Path):
    gj = json.loads(path.read_text())
    feats = gj["features"] if gj.get("type") == "FeatureCollection" else [gj]
    return unary_union([shape(f["geometry"]) for f in feats])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--basin", default="data/raw/meta/basin.geojson")
    ap.add_argument("--res", type=float, default=0.25)
    ap.add_argument("--out", default="data/raw/meta/era5_cells.csv")
    ap.add_argument("--min-area-km2", type=float, default=1.0, help="drop edge slivers smaller than this overlap")
    ap.add_argument("--no-check", action="store_true", help="skip the comparison with the Phase 0 cell list")
    a = ap.parse_args()

    basin = basin_polygon(Path(a.basin))
    tr = Transformer.from_crs("EPSG:4326", "EPSG:5070", always_xy=True)
    to_m = lambda g: shapely.transform(g, lambda c: np.column_stack(tr.transform(c[:, 0], c[:, 1])))  # noqa: E731
    basin_m = to_m(basin)
    r, half = a.res, a.res / 2
    x0, y0, x1, y1 = basin.bounds
    rows = []
    for i in range(math.floor((y0 - half) / r), math.ceil((y1 + half) / r) + 1):
        for j in range(math.floor((x0 - half) / r), math.ceil((x1 + half) / r) + 1):
            lat, lon = round(i * r, 4), round(j * r, 4)
            ov = to_m(box(lon - half, lat - half, lon + half, lat + half)).intersection(basin_m)
            if ov.area > 0:
                if ov.area / 1e6 < a.min_area_km2:
                    print(f"dropped edge sliver {lat},{lon}: {ov.area / 1e6:.3f} km2")
                    continue
                rows.append({"lat": str(float(lat)), "lon": str(float(lon)), "area_km2": round(ov.area / 1e6, 4)})
    cells = pd.DataFrame(rows).sort_values(["lat", "lon"], key=lambda c: c.astype(float)).reset_index(drop=True)
    w = cells.area_km2 / cells.area_km2.sum()
    top4 = w.sort_values(ascending=False).head(4).sum()
    print(f"{len(cells)} cells, basin area {basin_m.area / 1e6:.1f} km2 (kept cells sum {cells.area_km2.sum():.1f}), 4 largest cells hold {top4:.1%} of the weight")
    print(cells.assign(weight=w.round(4)).to_string(index=False))

    if not a.no_check and PHASE0_CELLS.exists():
        ref = set(pd.read_csv(PHASE0_CELLS).cell)
        got = {f"{la},{lo}" for la, lo in zip(cells.lat, cells.lon)}
        if got != ref:
            raise SystemExit(f"cell list differs from Phase 0: missing {sorted(ref - got)}, extra {sorted(got - ref)}; not written")
        print("cell list matches the 13 Phase 0 cells")
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    cells.to_csv(a.out, index=False)
    print("wrote", a.out)


if __name__ == "__main__":
    main()
