# Utilities

Small reusable helpers that support the larger workflows.

## Tools

### `sde_feature_class_copy.py` (ArcGIS Pro script tool)
**What it does:** Copies a multi-value selection of feature classes from one enterprise geodatabase (SDE) connection to another, preserving feature dataset structure, stripping schema qualifiers, and creating missing feature datasets in the target.

**What problem it solves:** Moving selected layers between environments (for example DEV → TEST, or between database servers during a migration) without hand-recreating dataset containers or fighting schema-qualified names.

**Skills demonstrated:** ArcGIS Pro script tool parameters, path introspection against SDE connections, schema-name handling, defensive per-item error handling.

## Required packages
- ArcGIS Pro `arcpy` environment

## Example usage
Add to a Pro toolbox with 3 parameters (input SDE, output SDE, multi-value feature class list) and run from the Geoprocessing pane.

## Expected inputs / outputs
- Input/output `.sde` connections plus a selection of feature classes → copies in the target connection, inside matching feature datasets where applicable.

## What was sanitized or generalized
- Nothing environment-specific existed in this tool — it was already fully parameterized. Emoji-decorated messages were normalized to plain text for portability.
