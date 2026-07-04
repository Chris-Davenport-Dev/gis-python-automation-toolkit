"""
Fuzzy-match attribute values in a geodatabase table and export the matching
records to a new table.

Given a curated list of reference spellings for a target value (an owner name,
agency, vendor, etc.), this script finds every close match in the table using
difflib similarity scoring, builds a SQL WHERE clause from the matches, and
exports the selected records with TableToTable for reporting.

PUBLIC-SAFE EXAMPLE: paths and the reference list are generic samples. The
production version matched several hundred documented owner-name spellings
against a statewide parcel summary table.
"""

import difflib
import arcpy

arcpy.env.overwriteOutput = True

# --- Configuration (sample values) -------------------------------------------
gdb = r"C:\GIS_Automation\sample_project\Script_Output.gdb"
input_table = rf"{gdb}\sample_parcels_summary"
field_name = "FullOwnerName"
output_table_name = "outputselection_query"

# Reference spellings of the value being hunted (sample list).
reference_records = [
    "SAMPLE DEPARTMENT OF PUBLIC WORKS",
    "SAMPLE DEPT OF PUBLIC WORKS",
    "SAMPLE DEPT. OF PUBLIC WORKS",
    "SAMPLE DEPT PUB WORKS",
    "SAMPLE DPW",
    "SAMPLE PUBLIC WORKS DEPT",
    "SAMPLE CO DEPT OF PUBLIC WORKS",
]

# Loose similarity threshold (0.6 = 60% similar) to catch typos and
# abbreviations; tighten if false positives appear.
cutoff = 0.6

# Read every non-null value from the target field.
owner_names = [row[0] for row in arcpy.da.SearchCursor(input_table, [field_name]) if row[0]]

# Collect the close matches for each reference spelling.
matched_names = set()
for record in reference_records:
    matches = difflib.get_close_matches(record, owner_names, n=3, cutoff=cutoff)
    matched_names.update(matches)

if matched_names:
    # Build the IN clause, excluding a known false positive.
    matched_names_sql = ", ".join(f"'{name}'" for name in matched_names)
    where_clause = (
        f"({field_name} IN ({matched_names_sql})) "
        f"AND {field_name} NOT LIKE 'SAMPLE STATE OF'"
    )

    print(f"Matched names: {matched_names}")
    print(f"WHERE clause: {where_clause}")

    # Export the matching records to a new table for reporting.
    arcpy.TableToTable_conversion(input_table, gdb, output_table_name, where_clause)
    print(f"Exported {len(matched_names)} matched name variants to {gdb}\\{output_table_name}.")
else:
    print("No matches found.")
