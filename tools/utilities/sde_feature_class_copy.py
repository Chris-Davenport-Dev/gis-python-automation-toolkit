"""
ArcGIS Pro script tool: copy feature classes between two enterprise
geodatabase (SDE) connections, preserving feature dataset structure.

Given a multi-value selection of feature classes from the source connection,
the tool works out each feature class's dataset (if any), strips the schema
qualifier, creates the matching feature dataset in the target connection when
needed, and copies the data across.

Script tool parameters:
  0  Input SDE connection
  1  Output SDE connection
  2  Feature classes to copy (multi-value, semicolon separated)

PUBLIC-SAFE EXAMPLE: fully parameterized — no environment-specific values.
"""

import arcpy
import os


def main():
    input_sde = arcpy.GetParameterAsText(0)
    output_sde = arcpy.GetParameterAsText(1)
    fc_list = arcpy.GetParameterAsText(2).split(";")

    arcpy.AddMessage(f"Input SDE: {input_sde}")
    arcpy.AddMessage(f"Output SDE: {output_sde}")
    arcpy.AddMessage(f"Feature classes to copy:\n{fc_list}")

    for fc in fc_list:
        arcpy.AddMessage(f"\nProcessing: {fc}")

        try:
            # Work out where this feature class sits relative to the connection.
            rel_path = os.path.relpath(fc, input_sde)
            parts = rel_path.split(os.sep)

            if len(parts) == 2:
                # Inside a feature dataset: <dataset>/<feature class>
                full_dataset_name, fc_name = parts
                dataset_name = full_dataset_name.split(".")[-1]  # strip schema qualifier
                out_dataset = os.path.join(output_sde, dataset_name)

                # Create the dataset in the target if it does not exist yet.
                if not arcpy.Exists(out_dataset):
                    sr = arcpy.Describe(os.path.join(input_sde, full_dataset_name)).spatialReference
                    arcpy.management.CreateFeatureDataset(output_sde, dataset_name, sr)
                    arcpy.AddMessage(f"Created feature dataset: {dataset_name}")

                out_path = os.path.join(out_dataset, fc_name.split(".")[-1])
            elif len(parts) == 1:
                # Standalone feature class at the connection root.
                fc_name = parts[0]
                out_path = os.path.join(output_sde, fc_name.split(".")[-1])
            else:
                arcpy.AddWarning(f"Unexpected path structure, skipping: {fc}")
                continue

            arcpy.management.Copy(in_data=fc, out_data=out_path)
            arcpy.AddMessage(f"Copied to: {out_path}")

        except Exception as e:
            arcpy.AddError(f"Failed to copy '{fc}': {e}")


if __name__ == "__main__":
    main()
