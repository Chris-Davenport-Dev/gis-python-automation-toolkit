# Reporting & Excel/CSV Outputs

Turning geodatabase records into reviewable reports.

## Tools

### `fuzzy_query_export.py`
**What it does:** Fuzzy-matches a curated list of reference spellings against a table field using `difflib`, generates a SQL WHERE clause from the matches (with false-positive exclusion), and exports the selected records to a new geodatabase table for reporting.

**What problem it solves:** Producing a defensible record set when the value you are querying has been typed dozens of different ways over the years — exact queries under-report, and manual review of the whole table doesn't scale.

**Skills demonstrated:** Fuzzy record matching, dynamic SQL generation, SearchCursor data access, TableToTable exports, threshold tuning for QA review.

## Required packages
- ArcGIS Pro `arcpy` environment (difflib is standard library)

## Example usage
```bash
# Run inside the ArcGIS Pro Python environment after setting the config paths
python fuzzy_query_export.py
```

## Expected inputs
- A geodatabase table with the target text field (see `sample_data/sample_owner_names.csv` for the flavor of data this handles)

## Expected outputs
- A new geodatabase table containing only the matched records, plus console output of the matched variants and generated WHERE clause

## What was sanitized or generalized
- Real user-profile paths replaced with `C:\GIS_Automation\sample_project\`
- The production reference list (hundreds of real owner-name spellings) replaced with a short generic sample
- Related CSV/Excel reporting variants of this script exist in the private version; this example shows the core pattern

## Related
The ArcGIS Pro script tool version of this pattern (feature classes, tool parameters, exclusion lists) lives in [`tools/geodatabase_validation/fuzzy_owner_match_tool.py`](../geodatabase_validation/fuzzy_owner_match_tool.py).
