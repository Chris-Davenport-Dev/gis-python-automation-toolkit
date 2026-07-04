# GIS Python Automation Toolkit

A collection of **sanitized, public-safe GIS automation examples** by Christopher Davenport — a geospatial systems and data automation professional working in enterprise GIS.

These scripts are rebuilt versions of real automation developed for production enterprise GIS environments (ArcGIS Enterprise, ArcGIS Server, enterprise geodatabases, and file geodatabase distribution workflows). All names, paths, servers, and data references have been replaced with generic samples so the patterns can be shared publicly.

**No internal systems, credentials, private data, or agency infrastructure details are included.**

## Featured Tools

| Tool | What it does |
|---|---|
| [Enterprise Content Inventory](tools/enterprise_content_inventory/) | Inventories registered enterprise geodatabases on an ArcGIS Server site with password-masked connection strings, JSON/CSV output, and redacted logging. |
| [AGOL / Portal / Server Admin](tools/agol_portal_admin/) | ArcGIS Server administration patterns: site-wide service usage reporting via the Admin REST API, and a dry-run-first data store hostname swap for server migrations. |
| [Geodatabase Validation](tools/geodatabase_validation/) | Fuzzy attribute matching to find inconsistent owner-name records, and log-driven key comparison for QA of raster/table joins. |
| [Archiving & Exports](tools/archiving_and_exports/) | A script tool that archives enterprise feature classes with date-stamped names, and a staged refresh workflow that rebuilds and distributes file geodatabases across multiple network locations with schema-lock checks. |
| [Reporting & Excel/CSV Outputs](tools/reporting_and_excel_outputs/) | Fuzzy-matched attribute querying with SQL WHERE-clause generation and table export for reporting workflows. |
| [Utilities](tools/utilities/) | Small reusable helpers, including a parameterized SDE-to-SDE feature class copy script tool. |

## Skills Demonstrated

- Python scripting
- ArcPy automation
- pandas data handling
- GIS data validation and QA/QC
- Geodatabase workflow support (enterprise and file geodatabases)
- CSV/Excel reporting
- Repeatable QA/QC workflows
- ArcGIS Enterprise / ArcGIS Online administration patterns (Admin REST API, tokens, service manifests)
- Dry-run-first design, logging, and log redaction for administrative scripts
- Documentation and maintainable script structure

## Repository Layout

```
tools/                          Sanitized automation examples, grouped by purpose
  enterprise_content_inventory/
  geodatabase_validation/
  archiving_and_exports/
  reporting_and_excel_outputs/
  agol_portal_admin/
  utilities/
sample_data/                    Fake, public-safe sample inputs
templates/                      Reusable script scaffolding
docs/                           Extended documentation
notes/                          Design notes and roadmap
```

## Public-Safe Notice

Every script in this repository has been sanitized for public release:

- Server names, portal URLs, and machine names are replaced with samples such as `sample-server.example.com` or `SAMPLE-SQL-NEW`.
- Database, geodatabase, and feature class names are replaced with generic names such as `SampleEnterpriseGDB` and `SampleFeatureClass`.
- File and network paths are replaced with placeholders such as `C:/GIS_Automation/sample_project/`.
- No credentials, tokens, connection files (`.sde`/`.ags`), or real agency data are included.
- Where scripts originally referenced production datasets, the logic is preserved and the references are generalized.

These examples are intended as a professional portfolio and a learning/reference toolkit — review and adapt configuration values before using them in any real environment.

## Requirements

Most tools require the ArcGIS Pro `arcpy` Python environment. Pure-Python tools note their own requirements (`requests`, `pandas`) in their READMEs.
