# Interactive Agricultural Web Mapping GIS

## Project overview

Turn a 2024 French agricultural parcel extract into a quality-checked, offline Leaflet map.

## Business problem and objectives

A parcel analyst needs trustworthy areas and a portable way to inspect and export crop groups. The evaluation defines a simple reference, a fixed protocol and output a reader can inspect and reproduce.

## Dataset

All features returned by the pinned RPG Parcelles 2024 WFS bounding-box query in Haute-Garonne. Full intersecting parcel geometries are analyzed.

## Data source and license

RPG PARCELLES 2024 © IGN / ASP, Licence Ouverte Etalab 2.0. This repository uses simplified derivative geometries in its map. Vendored Leaflet is covered by the separate BSD license in `vendor/LICENSE`.

- [IGN RPG data and attribution](https://geoservices.ign.fr/rpg)
- [Registre parcellaire graphique catalog](https://www.data.gouv.fr/datasets/registre-parcellaire-graphique-rpg)

## Architecture and technologies

Verified data snapshot → prepared observations → baseline and evaluation → aggregate outputs → offline interactive dashboard.

Python, Shapely, pyproj, JavaScript, Leaflet, SIG, Jupyter. The input URLs and content hashes are in [the source manifest](data/source-manifest.json). The [analysis notebook](notebooks/analysis.ipynb) independently reopens the verified inputs and displays the measured results.

## Exploratory analysis, models and evaluation

Validate completeness and unique parcel identifiers, repair invalid geometries and precompute WGS84 geodesic hectares. Use Lambert-93 planar area as a reference comparison. Summarize area, density and concentration by crop group. The web map renders topology-preserving simplified output with a crop-group filter, minimum area and GeoJSON export.

## Results

2,741 parcels in 20 groups covered 8,134.8 full-parcel geodesic hectares. Thirty-three invalid geometries were repaired. The median parcel area was 1.12 ha and the median relative disagreement between measurement methods was 0.042%.

Detailed values are stored in [metrics.json](reports/metrics.json).

## Visualizations

![Crop area by group](reports/figures/crop-area-by-group.png)

![Parcel area concentration](reports/figures/parcel-area-concentration.png)

![Parcel centroid grid](reports/figures/parcel-centroid-grid.png)

![Parcel crop map](reports/figures/parcel-crop-map.png)

![Parcel size distribution](reports/figures/parcel-size-distribution.png)

![Projection area difference](reports/figures/projection-area-difference.png)

## Installation and reproducibility

Use Python 3.13 in a virtual environment and run the following commands from the project root. The first run downloads the pinned data over HTTPS and verifies SHA-256. Subsequent runs reuse verified files from `data/raw/`.

```powershell
python -m venv .venv
. .venv/Scripts/Activate.ps1
python -m pip install -r requirements.txt
python study.py
python -m pytest -q
python -c "import nbformat; from nbclient import NotebookClient; NotebookClient(nbformat.read('notebooks/analysis.ipynb', as_version=4), kernel_name='python3', timeout=180).execute()"
```

## Application demo

Open [the offline Leaflet map](dashboard.html). Choose a crop group, enter a minimum area in hectares or select a parcel for its details. Download the filtered geometry as GeoJSON.

![Dashboard in Microsoft Edge](reports/figures/dashboard.png)

## Limitations

Areas include whole parcels intersecting the query bounds. The map uses simplified shapes and anonymous declarations, with no cadastral boundary or ownership inference.

## Future improvements

Add a separately computed clipped-area view and record the geometric change introduced by each repair.
