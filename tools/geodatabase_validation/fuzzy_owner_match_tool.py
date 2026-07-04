"""
ArcGIS Pro script tool: select parcels whose owner name fuzzy-matches an
agency's many historical name spellings.

Decades of parcel records accumulate dozens of spellings, abbreviations, and
typos for the same owning agency ("SAMPLE DEPT OF PUBLIC WORKS",
"SAMPLE DEPT. PUB WORKS", "SMPL DPW", ...). An exact-match query misses most
of them. This tool uses difflib similarity matching against a curated
reference list to find all variants, builds a SQL WHERE clause from the
matches, and exports both a full copy and a filtered feature class.

Script tool parameters:
  0  Input feature class (parcel/boundary feature class)
  1  Output location (file geodatabase)
  2  Name for the copied (unfiltered) feature class
  3  Name for the final filtered feature class

PUBLIC-SAFE EXAMPLE: the reference list below is a short generic sample.
In production this list contained several hundred documented spelling
variants harvested from real parcel data.
"""

import arcpy
import difflib

arcpy.env.overwriteOutput = True

# --- Script tool parameters -------------------------------------------------
input_fc = arcpy.GetParameterAsText(0)
output_location = arcpy.GetParameterAsText(1)
copied_fc_name = arcpy.GetParameterAsText(2)
final_fc_name = arcpy.GetParameterAsText(3)

owner_field = "FullOwnerName"

# --- Reference spellings of the target owner (sample values) -----------------
reference_records = [
    "SAMPLE DEPARTMENT OF PUBLIC WORKS",
    "SAMPLE DEPT OF PUBLIC WORKS",
    "SAMPLE DEPT. OF PUBLIC WORKS",
    "SAMPLE DEPT PUB WORKS",
    "SAMPLE DPW",
    "SAMPLE PUBLIC WORKS DEPT",
    "SAMPLE PUBLIC WORKS DEPARTMENT",
    "SAMPLE CO DEPT OF PUBLIC WORKS",
    "SAMPLE COUNTY PUBLIC WORKS",
    "DEPT OF PUBLIC WORKS (SAMPLE)",
]

# Known near-matches that are NOT the target owner and must be excluded even
# if they clear the similarity threshold.
excluded_names = [
    "SAMPLE DEPARTMENT OF PARKS",
    "SAMPLE PUBLIC SERVICE DISTRICT",
    "SAMPLE COUNTY SCHOOLS",
]

# Similarity threshold: 0.6 = 60% similar. Loose enough to catch typos,
# tight enough to avoid unrelated owners (verify results before publishing).
cutoff = 0.6

# Step 1: Read unique owner names from the input feature class (skip nulls).
owner_names = set(
    row[0] for row in arcpy.da.SearchCursor(input_fc, [owner_field]) if row[0] is not None
)

# Step 2: Collect every owner value that closely matches a reference spelling.
matched_names = set()
for record in reference_records:
    matches = difflib.get_close_matches(record, owner_names, n=3, cutoff=cutoff)
    matched_names.update(matches)

# Step 3: Build the selection query and export.
if matched_names:
    matched_names_sql = ", ".join(f"'{name}'" for name in matched_names)
    exclusion_conditions = " AND ".join(
        f"{owner_field} NOT LIKE '{name}'" for name in excluded_names
    )
    where_clause = f"({owner_field} IN ({matched_names_sql})) AND {exclusion_conditions}"

    # Full copy for reference, then the filtered subset.
    arcpy.FeatureClassToFeatureClass_conversion(input_fc, output_location, copied_fc_name)
    arcpy.AddMessage(f"Copied boundary feature class to {output_location}/{copied_fc_name}.")

    arcpy.FeatureClassToFeatureClass_conversion(input_fc, output_location, final_fc_name, where_clause)
    arcpy.AddMessage(f"Exported queried-down feature class to {output_location}/{final_fc_name}.")
else:
    arcpy.AddMessage("No matches found.")
