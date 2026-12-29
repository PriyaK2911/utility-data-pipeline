# Austin Utility Data Integration Pipeline

A data-quality and network-connectivity workflow for electric substation and transmission line data around Austin, Texas. It cleans the exported data, checks that the network actually connects, validates line ends against substation locations, and publishes an interactive map of the results.

**Status:** local pipeline complete. Azure cloud deployment (Blob Storage and Azure Functions) is the planned next stage.

## Why this project

Utility GIS work depends on trustworthy connectivity: every line has to start and end at a real substation, and every substation has to be reachable. This project builds those checks on real, imperfect data and documents what they find, the same kind of validation that sits behind a Utility Network migration.

## Objectives

- Prepare utility datasets taken from ArcGIS Online Feature Services for analysis.
- Clean the data with Python and flag quality problems instead of hiding them.
- Check network connectivity from the attribute names (`SUB_1`, `SUB_2`) and, separately, from the line geometry.
- Analyse line endpoints and their distance to substations.
- Publish an interactive map and validation reports.

## Data sources

| Dataset | Source |
|---|---|
| Substations | [Substations Feature Service](https://services.arcgis.com/HQ0xoN0EzDPBOEci/ArcGIS/rest/services/Substations/FeatureServer) |
| Transmission and Distribution Infrastructure | [Transmission and Distribution Public Feature Service](https://services1.arcgis.com/ePo6UhbBpZFy1wO2/ArcGIS/rest/services/Transmission_and_Distribution_Public/FeatureServer) |

The layers were clipped to the Austin study area in ArcGIS Pro and exported to CSV and GeoJSON, which are the inputs to the scripts.

**Data attribution:** the original publisher and licensing terms should be confirmed from each ArcGIS Online item page. This project is for learning and portfolio purposes only.

## Technology stack

- **GIS:** ArcGIS Pro, ArcGIS Online (data source and preparation)
- **Programming:** Python 3.9 or newer
- **Libraries:** pandas, NetworkX
- **Mapping:** Leaflet with Esri basemaps (a single self-contained HTML file)
- **Data formats:** CSV, GeoJSON, Markdown reports
- **Publishing:** Git, GitHub, GitHub Pages

## What the pipeline does

### 1. Clean (`etl_clean.py`)

Reads the raw CSV exports and:
- drops the columns that were joined onto the lines file by mistake (46 columns down to 15) and keeps the 17 useful substation columns
- removes exact duplicate rows
- trims and standardises text, and parses the date columns
- flags missing or invalid coordinates, duplicate IDs and `NOT AVAILABLE` statuses

### 2. Check connectivity by name (`network_trace.py`)

Builds a graph with substations as nodes and lines as edges, using NetworkX. It reports connected components, isolated substations, and line endpoints that are missing from the substation layer, and runs a connected trace from any substation or a path between two substations.

### 3. Check connectivity by geometry (`spatial_check.py`)

Snaps each line end to the nearest substation (300 m by default), compares what the geometry touches with the `SUB_1` / `SUB_2` attributes, separates substations that share a name by ID, rebuilds the graph from the snapped ends, and writes the interactive map.

The name-based and geometry-based checks give the same component and isolated-substation counts, which supports the cleaned data.

## Results on the Austin extract

| Measure | Result |
|---|---|
| Substations | 91 (79 substations, 12 taps) |
| Transmission lines | 155 raw, 152 after removing 3 exact duplicates |
| Lines where geometry and attributes agree | 113 |
| Lines that leave the study area at one end (expected) | 32 |
| Lines to review | 7 |
| Line ends within 300 m of a substation | 266 of 304 |
| Connected components | 7 (the largest holds 88% of the network) |
| Isolated substations | 3 |

## Network map

[**View the interactive map**](https://priyak2911.github.io/utility-data-pipeline/)

![Austin Utility Network Map](docs/network_map.png)

Lines are coloured by check result. Dashed lines have status `NOT AVAILABLE`. Red points are isolated substations.

## Known data issues

- **Co-located facilities:** some lines name two facilities (for example Holly Street and Holly Power Plant, Decker and Decker Creek) while the layer holds one point for the site.
- **Two records for one site:** `MARSHALL FORD` appears twice, about 185 m apart.
- **Dangling line:** line `307451` (Wolf Lane to Wyldwood) ends in open land with no substation at either end.
- **Isolated substations:** Brackenridge and Harris have no line end within 1.5 km, which looks like a real data gap.
- **Placeholder endpoint:** one line records `NOT AVAILABLE` as a substation name.
- **Status `NOT AVAILABLE`:** 21 lines. This is treated as "status not recorded" and the lines are kept; `--in-service-only` excludes them.
- **Ambiguous dates:** values such as `03-05-2017` could be day-first or month-first.

## Outputs

| File | What it holds |
|---|---|
| `data/clean/substations_clean.csv`, `lines_clean.csv` | Cleaned tables with check flags |
| `data/clean/validation_report.md` | Cleaning and data-quality summary |
| `data/clean/network_report.md` | Name-based connectivity report |
| `data/clean/unmatched_endpoints.csv` | Line endpoints missing from the substation layer |
| `data/clean/spatial_report.md` | Geometry-based validation report |
| `data/clean/line_endpoint_snaps.csv` | Every line end with its snapped substation and check result |
| `data/clean/network_map.html` | Interactive map |

## Repository structure

```text
utility-data-pipeline/
├── data/
│   ├── raw/            original exports (CSV and GeoJSON)
│   └── clean/          cleaned tables, reports and the map
├── docs/
│   ├── index.html      published copy of the map
│   └── network_map.png
├── etl_clean.py
├── network_trace.py
├── spatial_check.py
├── profile_data.py
├── requirements.txt
└── README.md
```

## Running the project

1. Clone the repository and open its folder:

```bash
git clone https://github.com/PriyaK2911/utility-data-pipeline.git
cd utility-data-pipeline
```

2. Install the libraries:

```bash
pip install -r requirements.txt
```

3. Run the scripts from the repository root. Run `etl_clean.py` first; the other two can run in either order afterwards:

```bash
python etl_clean.py
python network_trace.py        # try: --start "MCNEIL" --hops 2
python spatial_check.py        # try: --tolerance 500
```

To update the published map, copy `data/clean/network_map.html` to `docs/index.html` and push.

## Skills demonstrated

- Utility GIS data preparation from ArcGIS Online feature services
- Data cleaning and validation with Python and pandas
- Spatial validation: endpoint snapping and proximity checks
- Utility network connectivity assessment with graph analysis
- Documenting data quality issues clearly
- Interactive geospatial visualisation
- Git and GitHub version control and publishing

## Roadmap

- [x] Local ETL with data-quality flags
- [x] Name-based and geometry-based connectivity checks
- [x] Interactive map published with GitHub Pages
- [ ] Azure Blob Storage with `raw` and `clean` containers
- [ ] Azure Function with a blob trigger that runs the ETL on each upload
- [ ] Optional: publish the cleaned layers to ArcGIS Online
- [ ] Optional: map the data to an Esri Utility Network model

## Author

**Priya Kherwar**

GIS Analyst | GIS Data Visualization | Python and Spatial Data Automation

[GitHub profile](https://github.com/PriyaK2911)

---

*This project is developed for learning, demonstration and portfolio purposes.*
