# Geodatabase Validation

Data QA/QC examples: finding inconsistent attribute values and validating record-key strategies.

## Tools

### `fuzzy_owner_match_tool.py` (ArcGIS Pro script tool)
**What it does:** Uses `difflib` similarity matching to find every spelling variant of a target owner name in a parcel feature class, builds a SQL WHERE clause from the matches (with an explicit exclusion list for known false positives), and exports both an unfiltered copy and the filtered result.

**Problem it solves:** Identifying agency-owned parcels when decades of records contain dozens of abbreviations and typos for the same owner. Exact-match queries silently miss most of them.

**Skills demonstrated:** Fuzzy record matching, dynamic SQL WHERE-clause generation, ArcGIS Pro script tool parameters, SearchCursor data access, false-positive management.

### `compare_table_keys.py`
**What it does:** Parses a processing log for "orphan" (unmatched) raster records and writes a CSV comparing two key-derivation strategies side by side — the broken fixed-width split versus the corrected right-split.

**Problem it solves:** Diagnosing why a raster-to-database join failed for a subset of records, and proving the corrected key logic before re-running a long batch process.

**Skills demonstrated:** Log parsing, QA/QC reporting, string-key debugging, CSV output.

## Required packages
- `fuzzy_owner_match_tool.py`: ArcGIS Pro `arcpy` environment (difflib is standard library)
- `compare_table_keys.py`: Python 3 standard library only

## Example usage
- Add `fuzzy_owner_match_tool.py` to an ArcGIS Pro toolbox with 4 parameters (input feature class, output GDB, copied name, filtered name) and run from the Geoprocessing pane.
- `python compare_table_keys.py` after pointing the two path variables at your log and output location.

## Expected inputs / outputs
- Fuzzy match: parcel feature class with an owner-name field → copied + filtered feature classes in the target GDB.
- Key comparison: processing log → `key_comparison.csv` with original name and both key strategies.

## What was sanitized or generalized
- The production reference list (several hundred real owner-name spellings from public parcel records) is replaced with a 10-entry generic sample; the exclusion list is likewise generic.
- Machine/UNC paths and usernames replaced with `C:\GIS_Automation\sample_project\...`
