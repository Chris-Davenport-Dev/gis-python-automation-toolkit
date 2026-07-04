"""
Extract orphan record keys from a processing log and compare key-generation
strategies in a CSV report.

Context: a raster-footprint build process joined raster files to database
records using a key derived from the file name. A fixed 30-character split
produced broken keys for longer names; splitting from the right (dropping the
trailing chunks) produced correct keys. This QA script parses the run log,
pulls every "orphan" (unmatched) raster, and writes a side-by-side comparison
of both key strategies so the fix could be verified before re-running.

PUBLIC-SAFE EXAMPLE: paths are samples; the log format matches the real
process ("ORPHAN (No Match in DB): <file_name> | ...").
"""

import csv

# 1. Log file produced by the footprint build run
log_file_path = r"C:\GIS_Automation\sample_project\logs\footprint_build_log.txt"

# 2. Where the comparison spreadsheet will be saved
output_csv_path = r"C:\GIS_Automation\sample_project\out\key_comparison.csv"

extracted_data = []
unique_rasters = set()

with open(log_file_path, "r") as f:
    lines = f.readlines()

for line in lines:
    # Only the orphan lines carry the unmatched raster file names.
    if "ORPHAN (No Match in DB):" in line:
        try:
            raster_full_name = line.split("ORPHAN (No Match in DB):")[1].split("|")[0].strip()

            # Skip rasters that were logged more than once.
            if raster_full_name not in unique_rasters:
                unique_rasters.add(raster_full_name)

                # Strategy A: fixed 30-character split (the broken key).
                char_30_split = raster_full_name[:30]

                # Strategy B: reverse split — drop the last two underscore
                # chunks (e.g., "_001_UTM17N83") to recover the true key.
                reverse_split = raster_full_name.rsplit("_", 2)[0]

                extracted_data.append([raster_full_name, char_30_split, reverse_split])
        except Exception:
            pass

with open(output_csv_path, "w", newline="") as csvfile:
    writer = csv.writer(csvfile)
    writer.writerow(["Original File Name", "30-Character Split (Errored Key)", "Reverse Split (Corrected Key)"])
    writer.writerows(extracted_data)

print(f"Success! Extracted {len(extracted_data)} unique records.")
print(f"Spreadsheet saved to: {output_csv_path}")
