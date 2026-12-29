# Austin Utility Data Integration Pipeline

## Project Overview

This project demonstrates a GIS-based utility data integration and spatial validation workflow using electric utility infrastructure data for the Austin, Texas area.

The pipeline combines Python-based data processing, spatial validation, network connectivity checks, and interactive mapping to prepare utility datasets for further network analysis.

The project focuses on improving data quality, identifying spatial inconsistencies, and visualizing utility infrastructure through an automated workflow.

## Objectives

- Integrate utility infrastructure datasets from ArcGIS Online Feature Services.
- Prepare and clean raw utility datasets using Python.
- Clip source datasets to a defined Area of Interest (AOI).
- Perform spatial validation and identify potential connectivity issues.
- Analyse line endpoints and their proximity to substations.
- Generate interactive maps and validation reports.

## Data Sources

The project uses the following ArcGIS Online Feature Services as source datasets:

| Dataset | Source |
|---|---|
| Substations | [Substations Feature Service](https://services.arcgis.com/HQ0xoN0EzDPBOEci/ArcGIS/rest/services/Substations/FeatureServer) |
| Transmission and Distribution Infrastructure | [Transmission and Distribution Public Feature Service](https://services1.arcgis.com/ePo6UhbBpZFy1wO2/ArcGIS/rest/services/Transmission_and_Distribution_Public/FeatureServer) |

The source datasets were used as inputs for the project workflow and clipped to the Austin project Area of Interest.

**Data attribution:** The original publisher and licensing information are subject to verification through the respective ArcGIS Online item details.

## Technology Stack

- **GIS:** ArcGIS Pro, ArcGIS Online
- **Programming:** Python
- **Libraries:** Pandas, GeoPandas, Shapely, Folium (where used)
- **Data Formats:** CSV, GeoJSON
- **Version Control:** Git and GitHub
- **Publishing:** GitHub Pages

## Project Workflow

### 1. Data Acquisition

Utility infrastructure data was accessed through ArcGIS Online Feature Services, including substation and transmission/distribution line datasets.

### 2. Data Preparation and Cleaning

Python scripts were used to process and prepare utility datasets for subsequent spatial analysis.

The preparation workflow includes:
- Data inspection and cleaning.
- Attribute validation.
- Handling missing or inconsistent values.
- Preparing structured datasets for spatial checks.

### 3. Area of Interest (AOI) Clipping

The source datasets were clipped to the selected Austin, Texas study area to focus the analysis on the project boundary and reduce the geographic scope of the input data.

### 4. Spatial Validation

Spatial checks were performed to identify potential inconsistencies in the utility network datasets.

The validation workflow includes:
- Line endpoint analysis.
- Proximity checks between transmission lines and substations.
- Identification of potential endpoint snapping issues.
- Generation of spatial validation reports.

### 5. Network Analysis

The processed utility datasets were examined to understand spatial relationships and potential connectivity issues between infrastructure features.

### 6. Interactive Mapping

An interactive map was generated to visualize the processed utility infrastructure and support spatial inspection of the project outputs.

## Repository Structure

```text
utility-data-pipeline/
│
├── data/
│   ├── raw/
│   └── clean/
│       ├── line_endpoint_snaps.csv
│       ├── network_map.html
│       └── spatial_report.md
│
├── docs/
│   ├── index.html
│   └── network_map.png
│
├── etl_clean.py
├── network_trace.py
├── spatial_check.py
│
└── README.md
```

*Note: Update this structure if your actual repository contains additional files or different folder names.*

## Project Outputs

### Interactive Utility Network Map

Explore the published interactive map:

**[View Austin Utility Network Map](https://priyak2911.github.io/utility-data-pipeline/)**

![Austin Utility Network Map](docs/network_map.png)

### Spatial Validation Report

The project generates a spatial validation report summarizing the checks performed and the identified issues.

### Line Endpoint Analysis

The endpoint analysis output helps identify potential snapping and connectivity issues within the utility line dataset.

## Running the Project

1. Clone the repository:

```bash
git clone https://github.com/PriyaK2911/utility-data-pipeline.git
```

2. Navigate to the project directory:

```bash
cd utility-data-pipeline
```

3. Install the required Python libraries:

```bash
pip install pandas geopandas shapely folium
```

4. Run the processing scripts in the required workflow order:

```bash
python etl_clean.py
python spatial_check.py
python network_trace.py
```

*Note: Confirm the script execution order and dependencies against the current code before running.*

## Skills Demonstrated

- Utility GIS data integration
- Spatial data processing and validation
- Python-based GIS automation
- ArcGIS Online Feature Service integration
- AOI clipping and spatial analysis
- Utility network connectivity assessment
- Interactive geospatial visualization
- GitHub version control and project publishing

## Future Enhancements

- Integrate Esri Utility Network data models.
- Implement automated topology and connectivity validation.
- Expand network tracing capabilities.
- Develop a cloud-based utility data integration workflow.
- Improve reporting and data quality monitoring.

## Author

**Priya Kherwar**

GIS Analyst | GIS Data Visualization | Python & Spatial Data Automation

[GitHub Profile](https://github.com/PriyaK2911)

---

*This project is developed for learning, demonstration, and portfolio purposes.*
