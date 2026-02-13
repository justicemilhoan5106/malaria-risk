# DHS/MIS Data File Types Guide
## Understanding the File Formats in Malawi Survey Data

This guide explains all file types found in the DHS (Demographic and Health Surveys) and MIS (Malaria Indicator Surveys) datasets.

---

## Quick Reference Table

| Extension | Type | Purpose | Software to Open |
|-----------|------|---------|------------------|
| `.DTA` | Data | Main dataset (Stata format) | Stata, Python (pandas), R |
| `.csv` | Data | Comma-separated values | Excel, Python, R, any text editor |
| `.shp` | Geographic | Shapefile (vector geometry) | QGIS, ArcGIS, Python (geopandas) |
| `.dbf` | Geographic | Shapefile attribute table | Part of shapefile bundle |
| `.shx` | Geographic | Shapefile index | Part of shapefile bundle |
| `.prj` | Geographic | Projection/coordinate system | Part of shapefile bundle |
| `.sbn/.sbx` | Geographic | Spatial index files | Part of shapefile bundle |
| `.CPG` | Geographic | Character encoding | Part of shapefile bundle |
| `.DCT` | Documentation | Stata dictionary file | Text editor, Stata |
| `.DO` | Documentation | Stata do-file (code) | Text editor, Stata |
| `.MAP` | Documentation | Value label mapping | Text editor |
| `.FRQ/.FRW` | Documentation | Frequency tables | Text editor |
| `.DOC/.docx` | Documentation | Word documents | Microsoft Word |
| `.pdf` | Documentation | PDF documents | PDF reader |
| `.txt` | Documentation | Plain text (READMEs) | Any text editor |
| `.xml` | Metadata | XML metadata | Text editor, browser |

---

## Detailed File Type Descriptions

### 📊 DATA FILES

#### `.DTA` - Stata Dataset
**This is your PRIMARY data file.**

- **What it is:** Binary data file in Stata format containing the actual survey responses
- **Contains:** All variables, observations, value labels, and variable labels
- **How to use:**
  - **Python:** `pd.read_stata('file.DTA')` or `pyreadstat.read_dta('file.DTA')`
  - **R:** `haven::read_dta('file.DTA')`
  - **Stata:** `use "file.DTA"`
- **Key datasets:**
  - `MWHR*.DTA` - Household Recode (household-level data)
  - `MWIR*.DTA` - Individual Recode (women's interviews)
  - `MWKR*.DTA` - Children's Recode (child health data, including malaria RDT)
  - `MWPR*.DTA` - Household Member Recode (all household members)
  - `MWBR*.DTA` - Births Recode (birth history)
  - `MWMR*.DTA` - Men's Recode (men's interviews)

#### `.csv` - Comma-Separated Values
**Geospatial covariates are in this format.**

- **What it is:** Plain text tabular data, universally readable
- **Contains:** In this dataset, primarily geospatial/environmental covariates
- **How to use:**
  - **Python:** `pd.read_csv('file.csv')`
  - **R:** `read.csv('file.csv')`
  - **Excel:** Open directly
- **Key files:**
  - `MWGC*.csv` - Geospatial Covariates (malaria prevalence, climate, vegetation, etc.)

---

### 🗺️ GEOGRAPHIC/SHAPEFILE FILES

Shapefiles are a multi-file format for storing geographic data. **All files with the same base name must be kept together.**

#### `.shp` - Shapefile (Main Geometry)
- **What it is:** Contains the actual geographic shapes (points, lines, polygons)
- **Contains:** GPS coordinates of survey clusters (points)
- **How to use:**
  - **Python:** `geopandas.read_file('file.shp')`
  - **R:** `sf::st_read('file.shp')`
  - **QGIS/ArcGIS:** Open directly
- **Key files:** `MWGE*.shp` - Geographic Data (cluster locations)

#### `.dbf` - dBASE Database File
- **What it is:** Attribute table for the shapefile
- **Contains:** Data columns associated with each geographic feature (cluster ID, region, coordinates, urban/rural, etc.)
- **Note:** Automatically read when you open the .shp file

#### `.shx` - Shapefile Index
- **What it is:** Index file linking geometry to attributes
- **Contains:** Position index for quick access to shapes
- **Note:** Required companion to .shp file

#### `.prj` - Projection File
- **What it is:** Defines the coordinate reference system (CRS)
- **Contains:** Projection information (e.g., WGS84, UTM)
- **Note:** Critical for correctly positioning data on maps
- **DHS typically uses:** WGS84 (EPSG:4326)

#### `.sbn` and `.sbx` - Spatial Index Files
- **What it is:** ESRI spatial index for faster querying
- **Contains:** Spatial indexing information
- **Note:** Optional but improves performance in GIS software

#### `.CPG` - Code Page File
- **What it is:** Specifies character encoding
- **Contains:** Encoding specification (e.g., UTF-8)
- **Note:** Ensures text displays correctly

---

### 📝 DOCUMENTATION & METADATA FILES

#### `.DCT` - Stata Dictionary File
- **What it is:** Data dictionary defining variable positions and types
- **Contains:** Column specifications for reading fixed-width ASCII data
- **Use case:** Reference for understanding data structure; used with flat ASCII files
- **Example content:**
  ```
  dictionary {
    _column(1)   str2    hhid    %2s    "Household ID"
    _column(3)   byte    hv001   %3f    "Cluster number"
  }
  ```

#### `.DO` - Stata Do-File
- **What it is:** Stata script/program file
- **Contains:** Commands to read, label, and process the data
- **Use case:** 
  - Shows how DHS intended data to be processed
  - Contains value label definitions (what codes mean)
  - Can be adapted for your analysis
- **Tip:** Open in a text editor to see variable labels and value codes

#### `.MAP` - Value Label Mapping File
- **What it is:** Maps numeric codes to text labels
- **Contains:** Definitions like `1 = "Yes"`, `2 = "No"`, `9 = "Missing"`
- **Use case:** Reference for understanding coded responses
- **Example content:**
  ```
  H22
    0 "No"
    1 "Yes, last two weeks"
    8 "Don't know"
  ```

#### `.FRQ` - Frequency File
- **What it is:** Frequency distribution tables
- **Contains:** Count of responses for each variable value
- **Use case:** Quick overview of data distribution without loading full dataset

#### `.FRW` - Frequency Weights File
- **What it is:** Weighted frequency distributions
- **Contains:** Sample-weighted counts accounting for survey design
- **Use case:** Understanding population-representative distributions

#### `.DOC` / `.docx` - Microsoft Word Documents
- **What it is:** Survey documentation
- **May contain:** Questionnaires, interviewer manuals, variable descriptions
- **Use case:** Understanding survey methodology and question wording

#### `.pdf` - PDF Documents
- **What it is:** Portable Document Format files
- **May contain:** Survey reports, codebooks, methodology documents
- **Use case:** Official documentation and reports

#### `.txt` - Text Files
- **What it is:** Plain text files
- **Contains:** Usually README files with important notes
- **Key files:**
  - `DHS_README.txt` - Important notes about geographic data
  - `GPS_Displacement_README.txt` - Explains GPS displacement for privacy

#### `.xml` - XML Metadata
- **What it is:** Structured metadata in XML format
- **Contains:** Detailed metadata about shapefiles (creation date, extent, attributes)
- **Use case:** GIS software compatibility and metadata documentation

---

## DHS File Naming Convention

DHS uses a standardized naming system:

```
MW  GE  7A  FL  .shp
│   │   │   │
│   │   │   └── File type: FL=Flat, DT=Stata, SD=SAS, SV=SPSS
│   │   │
│   │   └── Survey round: 6=2012 MIS, 72=2014 MIS, 7A=2015-16 DHS, 7I=2017 MIS, 81=2024 DHS
│   │
│   └── Recode type: HR=Household, IR=Individual, KR=Children, PR=Member, GE=Geographic, GC=Geospatial
│
└── Country code: MW = Malawi
```

---

## Recommended Workflow

### For Your Malaria Analysis:

1. **Primary Data:** Use `.DTA` files (Stata format) - they contain labeled data
2. **Geographic Data:** Use `.shp` files with geopandas to get cluster locations
3. **Environmental Predictors:** Use `.csv` files (Geospatial Covariates)
4. **Documentation:** Reference `.DO` and `.MAP` files to understand variable coding

### Python Example:
```python
import pandas as pd
import geopandas as gpd
import pyreadstat

# Load main survey data
children_df, meta = pyreadstat.read_dta('MWKR7AFL.DTA')

# Load geographic data
geo_gdf = gpd.read_file('MWGE7AFL.shp')

# Load geospatial covariates
covariates_df = pd.read_csv('MWGC7BFL.csv')

# Merge on cluster ID (DHSCLUST or hv001)
```

---

## Important Notes

### GPS Displacement
DHS displaces GPS coordinates to protect respondent privacy:
- **Urban clusters:** Up to 2 km displacement
- **Rural clusters:** Up to 5 km displacement (1% displaced up to 10 km)
- This affects precision of geographic analyses but maintains relative positions

### Sample Weights
Always use sample weights (`hv005`, `v005`) for population-representative statistics:
```python
# Weight is stored as integer, divide by 1,000,000
df['weight'] = df['v005'] / 1000000
```

### Missing Values
DHS uses specific codes for missing data:
- `9`, `99`, `999` - Not applicable or missing
- `8`, `98`, `998` - Don't know
- Check `.DO` files for variable-specific codes

---

*Guide created for the Malawi Malaria Risk Analysis Project*
*Data sources: DHS Program (dhsprogram.com)*
