# Archiving & Exports

Repeatable data archiving and distribution workflows for enterprise geodatabase content.

## Tools

### `archive_feature_classes.py` (ArcGIS Pro script tool)
**What it does:** Reads a text file of feature class names, verifies each exists in the source enterprise geodatabase (with fuzzy "did you mean?" suggestions for typos), copies each to an archive file geodatabase, and date-stamps the archived names so repeated runs never collide.

**Problem it solves:** Making pre-change archives of production layers a one-click, mistake-resistant operation instead of a manual copy-paste ritual.

**Skills demonstrated:** ArcGIS Pro script tool design, workspace traversal (standalone + dataset feature classes), difflib fuzzy suggestions, defensive error handling with geoprocessing messages.

### `district_gdb_refresh.py`
**What it does:** A six-step staged workflow that rebuilds file geodatabases from enterprise (SDE) sources in a staging folder, backs up every district office's current GDBs, then overwrites each district's copies across network shares — testing for schema locks and writing a locked-data follow-up report along the way.

**Problem it solves:** Keeping distributed field-office GIS data in sync with the authoritative enterprise geodatabase on a schedule, safely (staging + backups first) and accountably (dated logs, lock reports).

**Skills demonstrated:** Multi-step ETL workflow design, enterprise-to-file-GDB distribution, schema-lock handling, structured logging, backup-before-overwrite discipline, spatial reference management.

## Required packages
- ArcGIS Pro `arcpy` environment

## Example usage
- Archive tool: add to a Pro toolbox with 3 parameters (layer list text file, SDE connection, archive GDB).
- District refresh: adjust the CONFIG block (staging path, SDE connections, district share lists) and run in the `arcpy` environment on a schedule.

## Expected inputs / outputs
- Archive: text file of layer names + SDE connection → date-stamped copies in the archive GDB.
- Refresh: SDE source data → refreshed file GDBs on every district share, plus dated run log and locked-data report.

## What was sanitized or generalized
- All district server shares replaced with `\\sample-districtNN\...` (production covered 10 district servers)
- Geodatabase, schema, and feature class names replaced with `SampleEnterpriseGDB` / `SampleFeatureClass` samples (production copied ~90 LRS feature classes)
- Internal network paths, SDE connection file names, and an author email address removed
- "Keep name" layer substrings generalized
