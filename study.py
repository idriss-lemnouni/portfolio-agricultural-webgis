"""Measure and explore complete IGN RPG parcels intersecting a fixed study window."""

import json

import numpy as np
import pandas as pd
from matplotlib.collections import PolyCollection
from pyproj import Geod, Transformer
from shapely import make_valid, orient_polygons
from shapely.geometry import mapping, shape
from shapely.ops import transform

from study_support import REPORT, ROOT, figure, report, save, snapshot, timed_load


SOURCE = "Source: IGN Registre Parcellaire Graphique 2024, Géoplateforme WFS. Licence Ouverte 2.0."
COLORS = ["#2a7e69", "#396c9c", "#a96a49", "#a08a37", "#725d8e", "#568048", "#688991", "#b58e74"]


def polygons(geom):
    if geom.geom_type == "Polygon":
        return [geom]
    if geom.geom_type in {"MultiPolygon", "GeometryCollection"}:
        return [part for item in geom.geoms for part in polygons(item)]
    return []


def load():
    content = json.loads(snapshot("parcels.geojson").read_text(encoding="utf-8"))
    features = content["features"]
    if content["numberMatched"] != len(features):
        raise ValueError("The WFS delivered an incomplete parcel set.")
    plan = Transformer.from_crs("EPSG:4326", "EPSG:2154", always_xy=True)
    geodesy = Geod(ellps="WGS84")
    rows, projected, map_data, repairs = [], [], [], 0
    ids = set()
    for obj in features:
        p = obj["properties"]
        key = str(p["id_parcel"])
        if key in ids:
            raise ValueError("WFS parcel IDs must be unique.")
        ids.add(key)
        geom = shape(obj["geometry"])
        a, b, c, d = geom.bounds
        if not (0 < a <= c < 3 and 42 < b <= d < 45):
            raise ValueError("Unexpected coordinates for the Haute-Garonne patch.")
        if not geom.is_valid:
            geom = make_valid(geom)
            repairs += 1
        projected_geom = transform(plan.transform, geom)
        map_area = projected_geom.area / 10000
        geographic = sum(abs(geodesy.geometry_area_perimeter(part)[0]) for part in polygons(orient_polygons(geom))) / 10000
        if geographic <= 0:
            raise ValueError(f"Parcel {key} has no polygonal area.")
        center = projected_geom.centroid
        row = {
            "id": key, "group": str(p["code_group"]), "crop": str(p["code_cultu"]),
            "area_ha": float(geographic), "projected_ha": float(map_area), "reported": p["surf_parc"],
            "east": center.x / 1000, "north": center.y / 1000,
        }
        rows.append(row)
        projected.append(projected_geom)
        map_data.append({"type": "Feature", "geometry": mapping(geom.simplify(.00003, preserve_topology=True)),
                         "properties": {**{k: row[k] for k in ("id", "group", "crop")}, "area_ha": round(geographic, 3)}})
    return pd.DataFrame(rows), projected, {"type": "FeatureCollection", "features": map_data}, repairs


def run():
    data, projected, map_data, repairs = timed_load(load)
    frequent = data.groupby("group").area_ha.sum().nlargest(7).index
    color = {code: COLORS[i] for i, code in enumerate(frequent)}
    fig, ax = figure("Registered agricultural parcels by crop group", "Lambert-93 easting (km)", "Northing (km)")
    pairs = [(np.asarray(poly.exterior.coords) / 1000, color.get(row.group, "#d1d8cc"))
             for geom, row in zip(projected, data.itertuples(), strict=True) for poly in polygons(geom)]
    ax.add_collection(PolyCollection([coords for coords, _ in pairs], facecolors=[col for _, col in pairs],
                                     edgecolors="white", linewidth=.13))
    ax.autoscale()
    ax.set_aspect("equal")
    for group in frequent:
        ax.scatter([], [], color=color[group], marker="s", label=f"Group {group}")
    ax.legend(ncol=2, fontsize=8)
    save(fig, "parcel-crop-map", SOURCE)
    fig, ax = figure("Summed full-parcel area by registry crop group", "Geodesic area (ha)", "RPG crop group")
    data.groupby("group").area_ha.sum().nlargest(12).sort_values().plot.barh(ax=ax, color="#177967")
    save(fig, "crop-area-by-group", SOURCE)
    fig, ax = figure("How registered parcels vary in size", "Parcel area (ha, log scale)", "Parcels")
    ax.hist(data.area_ha, bins=np.geomspace(data.area_ha.min(), data.area_ha.max(), 30), color="#177967")
    ax.set_xscale("log")
    save(fig, "parcel-size-distribution", SOURCE)
    fig, ax = figure("Lambert-93 planar versus ellipsoidal area", "Geodesic area (ha)", "Planar minus geodesic (ha)")
    ax.scatter(data.area_ha, data.projected_ha - data.area_ha, s=12, alpha=.35, color="#177967")
    ax.axhline(0, color="gray", linestyle="--")
    save(fig, "projection-area-difference", SOURCE)
    fig, ax = figure("Concentration of area among parcels", "Cumulative share of parcels, smallest first",
                     "Cumulative share of ellipsoidal area")
    cumulative = data.area_ha.sort_values().cumsum() / data.area_ha.sum()
    ax.plot(np.arange(1, len(cumulative) + 1) / len(cumulative), cumulative, color="#177967", label="RPG parcel area")
    ax.plot([0, 1], [0, 1], color="gray", linestyle="--", label="Equal-sized reference")
    ax.legend()
    save(fig, "parcel-area-concentration", SOURCE)
    fig, ax = figure("Median parcel area within 1 km centroid cells", "Lambert-93 easting (km)", "Northing (km)")
    binned = data.groupby([np.floor(data.east), np.floor(data.north)]).area_ha.agg(["median", "size"]).reset_index()
    mark = ax.scatter(binned.east + .5, binned.north + .5, c=binned["median"], s=12 + 2 * binned["size"], cmap="viridis")
    ax.set_aspect("equal")
    fig.colorbar(mark, ax=ax, label="Median full-parcel area (ha)")
    save(fig, "parcel-centroid-grid", SOURCE)
    residual = 100 * (data.projected_ha / data.area_ha - 1)

    template = (ROOT / "map_template.html").read_text(encoding="utf-8")
    payload = json.dumps(map_data, ensure_ascii=False).replace("<", "\\u003c")
    (ROOT / "dashboard.html").write_text(template.replace("%%PARCELS%%", payload), encoding="utf-8", newline="\n")
    data.groupby("group").area_ha.agg(["size", "sum", "median"]).to_csv(
        REPORT / "crop_groups.csv", float_format="%.5f",
    )
    report({"parcels": len(data), "repair_count": repairs, "crop_groups": int(data.group.nunique()),
            "total_full_parcel_geodesic_ha": float(data.area_ha.sum()), "median_parcel_ha": float(data.area_ha.median()),
            "median_projection_difference_percent": float(residual.median()),
            "crop_group_area_ha": data.groupby("group").area_ha.sum().to_dict()})


if __name__ == "__main__":
    run()
