# AGOL / Portal / Server Administration

ArcGIS Enterprise administration patterns built around the ArcGIS Server Admin REST API.

## Tools

### `server_usage_report.py`
**What it does:** Walks every folder on an ArcGIS Server site, creates a temporary usage report for a user-specified time window, exports per-service request counts to CSV, and deletes the temporary report afterward.

**Problem it solves:** Answers "which services are actually being used, and how much?" — essential input for service retirement decisions, capacity planning, and migration prioritization.

**Skills demonstrated:** Admin REST API usage reports, token generation, site/folder traversal, CSV reporting, runtime credential prompts (no stored secrets).

### `datastore_hostname_swap.py`
**What it does:** After a SQL Server migration, rewrites the old database hostname to the new one inside every affected service configuration: `manifest.json`/`manifest.xml`, `serviceconfiguration.json`, ImageServer configs, `.mapx` documents, and packed `.msd` archives (extracted, updated, re-zipped, replaced).

**Problem it solves:** A physical-to-virtual or server-replacement migration leaves hundreds of service manifests pointing at the retired SQL instance. Editing them by hand is impractical; republishing everything is worse. This updates them in place, **dry-run first** so every change is previewed in a log before anything is written.

**Skills demonstrated:** Enterprise GIS migration support, recursive JSON/XML manipulation, zip archive handling, dry-run-first design, structured logging, named-instance regex handling.

## Required packages
- Python 3.9+ (standard library only; `arcpy` optional for scratch-folder resolution)

## Example usage
```bash
python server_usage_report.py
python datastore_hostname_swap.py   # review log, then set DRY_RUN = False
```

## Expected inputs
- Usage report: admin credentials (prompted), report time window, output CSV name.
- Hostname swap: paths to `arcgisinput` and `config-store\services`, old/new SQL instance names — all set in the CONFIG block.

## Expected outputs
- Usage report: CSV of `Service Name, RequestCount`.
- Hostname swap: updated service configuration files plus a full audit log; in dry-run mode, a preview log only.

## What was sanitized or generalized
- Real server hostnames and SQL instance names replaced with `sample-server.example.com`, `SAMPLE-SQL-OLD`, `SAMPLE-SQL-NEW`
- Real ArcGIS Server directory paths replaced with `C:\GIS_Automation\sample_project\...`
- Hardcoded output names replaced with prompts/samples; password entry moved to `getpass`
