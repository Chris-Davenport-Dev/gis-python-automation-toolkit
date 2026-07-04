"""
Staged refresh of distributed file geodatabases from enterprise source data.

Field offices ("districts") each hold local copies of two file geodatabases
that must be refreshed from the authoritative enterprise geodatabase on a
schedule. This workflow:

  Step 1  Builds fresh template GDBs in a staging ("outbound") folder
  Step 2  Creates the standard feature datasets in the primary GDB
  Step 3  Copies enterprise data (SDE) into the staged GDBs
  Step 4  Backs up each district's current GDBs to that district's tmp folder
  Step 5  Overwrites each district's primary GDB, logging schema locks
  Step 6  Overwrites each district's reference GDB, logging schema locks

Every step logs to a dated log file, and locked feature classes are written to
a separate locked-data report so they can be followed up after the run.

PUBLIC-SAFE EXAMPLE: district shares, geodatabase names, SDE connections, and
feature class names are all samples (the production run covered 10 district
file shares and ~90 LRS feature classes).
"""

import arcpy
import logging
import traceback
from datetime import datetime

arcpy.env.overwriteOutput = True

# ---------------------------------------------------------------------------
# CONFIG (sample values)
# ---------------------------------------------------------------------------

date_suffix = datetime.now().strftime("_%m.%d.%Y")

primary_gdb_name = "SamplePrimary_PUB.gdb"
reference_gdb_name = "SampleReference_PUB.gdb"

base_path = r"C:\GIS_Automation\sample_project\district_refresh"

# Staging folder where fresh GDBs are built before distribution.
outbound_path = rf"{base_path}\Outbound_PUBs"
outbound_primary = rf"{outbound_path}\{primary_gdb_name}"
outbound_reference = rf"{outbound_path}\{reference_gdb_name}"

# SDE connection files for the authoritative enterprise geodatabases.
sde_folder = rf"{base_path}\SDE_Connections"
reference_connection = rf"{sde_folder}\SampleEnterpriseGDB_Reference.sde"

# One entry per district file share (production used 10 district servers).
tmplist = [
    r"\\sample-district01\GIS\tmp",
    r"\\sample-district02\GIS\tmp",
    r"\\sample-district03\GIS\tmp",
]
primary_list = [
    rf"\\sample-district01\GIS\GIS_Database\{primary_gdb_name}",
    rf"\\sample-district02\GIS\GIS_Database\{primary_gdb_name}",
    rf"\\sample-district03\GIS\GIS_Database\{primary_gdb_name}",
]
reference_list = [
    rf"\\sample-district01\GIS\GIS_Database\{reference_gdb_name}",
    rf"\\sample-district02\GIS\GIS_Database\{reference_gdb_name}",
    rf"\\sample-district03\GIS\GIS_Database\{reference_gdb_name}",
]

# Enterprise feature classes copied into the reference GDB
# (production listed ~90 LRS event and network feature classes).
input_features = [
    rf"{reference_connection}\SampleEnterpriseGDB.SCHEMA.SampleCenterline",
    rf"{reference_connection}\SampleEnterpriseGDB.SCHEMA.SampleMilepoint",
    rf"{reference_connection}\SampleEnterpriseGDB.SCHEMA.SampleFeatureClass_Traffic",
    rf"{reference_connection}\SampleEnterpriseGDB.SCHEMA.SampleFeatureClass_SpeedLimit",
    rf"{reference_connection}\SampleEnterpriseGDB.SCHEMA.SampleCounties",
]
input_features_str = ";".join(input_features)

# Spatial reference for all staged data (NAD 1983 UTM Zone 17N).
utm17n = arcpy.SpatialReference(26917)

# Standard feature datasets in the primary GDB.
datasetlist = ["Boundaries", "Cultural", "Economic", "Environmental", "Hydrology", "Routes", "Transportation"]

# Logging: dated run log plus a separate locked-data report.
log_file_base = rf"{base_path}\Log_File\District_GDB_Refresh"
locked_data_file = f"{log_file_base}\\Locked_Data{date_suffix}.txt"
log_file = f"{log_file_base}{date_suffix}.log"
logging.basicConfig(
    filename=log_file,
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)


def log_message(msg):
    """Log to both the run log and the geoprocessing messages pane."""
    logging.info(msg)
    arcpy.AddMessage(msg)


def log_error(msg):
    logging.error(msg)
    arcpy.AddError(msg)


def check_locked_data(fc_path, district_number, dataset_name, locked_data_list, locked_file_path):
    """Test a feature class for a schema lock; record locked items for follow-up."""
    try:
        if arcpy.management.TestSchemaLock(fc_path):
            log_message(
                f"District {district_number} feature class {fc_path} in dataset "
                f"{dataset_name} is locked and cannot be overwritten."
            )
            locked_data_list.append(
                f"District {district_number} feature class {fc_path} in dataset {dataset_name}"
            )
            with open(locked_file_path, "a") as locked_file:
                locked_file.write(
                    f"District {district_number} feature class {fc_path} in dataset "
                    f"{dataset_name} is locked and cannot be overwritten.\n"
                )
            return True
        return False
    except Exception as e:
        logging.error(f"Error checking lock for {fc_path}: {e}")
        traceback.print_exc()
        return False


# ---------------------------------------------------------------------------
# Step 1: Create fresh GDB templates in the staging folder
# ---------------------------------------------------------------------------
log_message(f"Step 1 of 6: Create GDB templates in Outbound folder ({datetime.now():%Y-%m-%d %H:%M:%S})")
try:
    for gdb_path, gdb_name in ((outbound_primary, primary_gdb_name), (outbound_reference, reference_gdb_name)):
        if arcpy.Exists(gdb_path):
            arcpy.management.Delete(gdb_path)
            log_message(f"Deleted existing outbound GDB: {gdb_name}")

        with arcpy.EnvManager(outputCoordinateSystem=utm17n):
            arcpy.management.CreateFileGDB(out_folder_path=outbound_path, out_name=gdb_name, out_version="CURRENT")
        log_message(f"Created outbound GDB: {gdb_name}")
except Exception as e:
    log_error(f"Error creating GDB templates: {e}")
    raise

# ---------------------------------------------------------------------------
# Step 2: Create feature datasets in the staged primary GDB
# ---------------------------------------------------------------------------
log_message(f"Step 2 of 6: Create feature datasets in primary outbound GDB ({datetime.now():%Y-%m-%d %H:%M:%S})")
for ds in datasetlist:
    try:
        with arcpy.EnvManager(outputCoordinateSystem=utm17n):
            arcpy.management.CreateFeatureDataset(
                out_dataset_path=outbound_primary, out_name=ds, spatial_reference=utm17n
            )
        log_message(f"Created feature dataset: {ds}")
    except Exception as e:
        log_error(f"Failed to create feature dataset '{ds}': {e}")
        raise

# ---------------------------------------------------------------------------
# Step 3: Copy enterprise (SDE) data into the staged GDBs
# ---------------------------------------------------------------------------
log_message(f"Step 3 of 6: Copy enterprise data to outbound GDBs ({datetime.now():%Y-%m-%d %H:%M:%S})")

# A. Copy each standard feature dataset from SDE into the primary GDB.
for ds in datasetlist:
    try:
        arcpy.management.Copy(
            in_data=rf"{sde_folder}\SampleEnterpriseGDB_Primary.sde\SampleEnterpriseGDB.SCHEMA.{ds}",
            out_data=rf"{outbound_primary}\{ds}",
            data_type="Workspace",
        )
        log_message(f"Copied dataset '{ds}' from SDE to outbound GDB.")
    except Exception as e:
        log_error(f"Error copying dataset '{ds}' from SDE: {e}")
        raise

# B. Copy the reference feature classes into the reference GDB in one call.
try:
    arcpy.conversion.FeatureClassToGeodatabase(
        Input_Features=input_features_str,
        Output_Geodatabase=outbound_reference,
    )
    log_message("Copied reference feature classes from SDE to outbound GDB.")
except Exception as e:
    log_error(f"Error copying reference data from SDE: {e}")
    raise

# ---------------------------------------------------------------------------
# Step 4: Back up each district's current GDBs to its own tmp folder
# ---------------------------------------------------------------------------
log_message(f"Step 4 of 6: Back up district GDBs to tmp folders ({datetime.now():%Y-%m-%d %H:%M:%S})")
for i, primary_path in enumerate(primary_list):
    district_number = i + 1
    for src, name in ((primary_path, primary_gdb_name), (reference_list[i], reference_gdb_name)):
        try:
            backup_path = rf"{tmplist[i]}\{name}"
            arcpy.management.Copy(in_data=src, out_data=backup_path, data_type="Workspace")
            log_message(f"Backed up {name} for District {district_number} to {backup_path}")
        except Exception as e:
            log_error(f"Failed to back up {name} for District {district_number}: {e}")
            traceback.print_exc()

# ---------------------------------------------------------------------------
# Step 5: Overwrite each district's primary GDB (with lock checks)
# ---------------------------------------------------------------------------
log_message(f"Step 5 of 6: Overwrite district primary GDBs ({datetime.now():%Y-%m-%d %H:%M:%S})")
locked_data = []

for i, primary_path in enumerate(primary_list):
    district_number = i + 1
    try:
        # Record any schema locks first so the follow-up list is complete.
        for ds in datasetlist:
            feature_classes = arcpy.ListFeatureClasses("*", "All", f"{primary_path}\\{ds}") or []
            for fc in feature_classes:
                check_locked_data(fc, district_number, ds, locked_data, locked_data_file)

        try:
            arcpy.management.Copy(in_data=outbound_primary, out_data=primary_path, data_type="Workspace")
            log_message(f"District {district_number} primary GDB has been updated with new data.")
        except Exception as e:
            log_error(f"Error overwriting primary GDB for District {district_number}: {e}")
            traceback.print_exc()
    except Exception as e:
        log_error(f"Error processing District {district_number} primary GDB: {e}")
        traceback.print_exc()

if locked_data:
    log_message(f"Step 5 summary: locked feature classes not overwritten: {', '.join(locked_data)}")
else:
    log_message("Step 5 summary: no feature classes were locked during the primary overwrite.")

# ---------------------------------------------------------------------------
# Step 6: Overwrite each district's reference GDB (with lock checks)
# ---------------------------------------------------------------------------
log_message(f"Step 6 of 6: Overwrite district reference GDBs ({datetime.now():%Y-%m-%d %H:%M:%S})")
locked_data_ref = []

for i, reference_path in enumerate(reference_list):
    district_number = i + 1
    try:
        feature_classes = arcpy.ListFeatureClasses("*", "All", reference_path) or []
        for fc in feature_classes:
            check_locked_data(fc, district_number, "Reference", locked_data_ref, locked_data_file)

        try:
            arcpy.management.Copy(in_data=outbound_reference, out_data=reference_path, data_type="Workspace")
            log_message(f"District {district_number} reference GDB has been updated with new data.")
        except Exception as e:
            log_error(f"Error overwriting reference GDB for District {district_number}: {e}")
            traceback.print_exc()
    except Exception as e:
        log_error(f"Error processing District {district_number} reference GDB: {e}")
        traceback.print_exc()

# Final locked-data report for follow-up.
if locked_data or locked_data_ref:
    with open(locked_data_file, "a") as locked_file:
        locked_file.write(f"\nLocked Data for {datetime.now():%Y-%m-%d %H:%M:%S}:\n")
        for locked_item in locked_data + locked_data_ref:
            locked_file.write(f"{locked_item}\n")
    log_message(f"Locked data for this run has been written to {locked_data_file}")
else:
    log_message("No locked data to write.")

log_message("Script execution completed successfully.")
