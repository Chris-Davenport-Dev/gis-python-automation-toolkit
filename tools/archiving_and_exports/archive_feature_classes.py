"""
ArcGIS Pro script tool: archive enterprise feature classes to a file
geodatabase with date-stamped names.

Reads a simple text file of feature class names, verifies each one exists in
the source enterprise geodatabase (suggesting close matches for typos), copies
it to an archive geodatabase, and appends the current date to the archived
name so repeated runs never collide.

Script tool parameters:
  0  Text file listing feature class names to archive (one per line)
  1  Source SDE connection
  2  Archive file geodatabase

PUBLIC-SAFE EXAMPLE: no environment-specific values; the "do not rename"
substrings are generic samples of layers whose names must stay stable.
"""

import arcpy
import difflib
import os
from datetime import datetime

# Layers whose archived copies must keep their exact names (consumed downstream
# by name); everything else gets a date suffix.
KEEP_NAME_SUBSTRINGS = ("SampleRoutes_", "SampleDistrictLayer_")


def list_feature_classes(sde_connection):
    """List every feature class in the workspace, standalone and inside datasets."""
    arcpy.env.workspace = sde_connection
    arcpy.env.overwriteOutput = True
    all_feature_classes = []

    standalone_fcs = arcpy.ListFeatureClasses()
    if standalone_fcs:
        all_feature_classes.extend(standalone_fcs)

    datasets = arcpy.ListDatasets()
    if datasets:
        for dataset in datasets:
            dataset_fcs = arcpy.ListFeatureClasses(feature_dataset=dataset)
            if dataset_fcs:
                all_feature_classes.extend(dataset_fcs)

    return all_feature_classes


def suggest_closest_match(user_layer, feature_classes):
    """Offer a 'did you mean' suggestion when a requested layer isn't found."""
    closest_matches = difflib.get_close_matches(user_layer, feature_classes, n=3, cutoff=0.6)
    return closest_matches[0] if closest_matches else None


def archive_layer(layer, sde_connection, output_gdb):
    """Copy one feature class into the archive GDB and date-stamp its name."""
    try:
        arcpy.env.workspace = sde_connection

        if not arcpy.Exists(output_gdb):
            arcpy.AddError(f"Output geodatabase '{output_gdb}' does not exist.")
            return False

        output_fc = os.path.join(output_gdb, layer.split(".")[-1])
        arcpy.FeatureClassToGeodatabase_conversion(layer, output_gdb)
        arcpy.AddMessage(f"'{layer}' has been archived (copied).")

        # Date-stamp unless this layer's name must stay stable.
        if not any(substr in layer for substr in KEEP_NAME_SUBSTRINGS):
            date_suffix = datetime.now().strftime("_%m%d%Y")
            base_layer_name = layer.split(".")[-1]  # drop the schema qualifier
            renamed_fc = os.path.join(output_gdb, f"{base_layer_name}{date_suffix}")
            arcpy.Rename_management(output_fc, renamed_fc)
            arcpy.AddMessage(f"'{layer}' has been renamed to '{renamed_fc}'.")

        return True
    except Exception as e:
        arcpy.AddError(f"Error archiving '{layer}': {e}")
        return False


def read_layers_from_file(file_path):
    """Read the requested layer names, stripping quotes and blank lines."""
    try:
        with open(file_path, "r") as f:
            layers = f.readlines()
        return [layer.strip().replace('"', "") for layer in layers if layer.strip()]
    except Exception as e:
        arcpy.AddError(f"Error reading file '{file_path}': {e}")
        return []


def main():
    file_path = arcpy.GetParameterAsText(0)       # input text file
    sde_connection = arcpy.GetParameterAsText(1)  # source SDE connection
    output_gdb = arcpy.GetParameterAsText(2)      # archive geodatabase

    user_layers = read_layers_from_file(file_path)
    if not user_layers:
        arcpy.AddError("No valid layers found in the file. Exiting the script.")
        return

    feature_classes = list_feature_classes(sde_connection)

    for user_layer in user_layers:
        arcpy.AddMessage(f"\nChecking layer: '{user_layer}'...")

        if user_layer in feature_classes:
            arcpy.AddMessage(f"'{user_layer}' was found. Proceeding to archive...")
            if not archive_layer(user_layer, sde_connection, output_gdb):
                arcpy.AddError(f"Archiving failed for '{user_layer}'.")
        else:
            arcpy.AddError(f"'{user_layer}' was not found. Please check the name and try again.")
            suggestion = suggest_closest_match(user_layer, feature_classes)
            if suggestion:
                arcpy.AddWarning(f"Did you mean '{suggestion}'?")


if __name__ == "__main__":
    main()
