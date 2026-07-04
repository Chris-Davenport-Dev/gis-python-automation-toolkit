# Enterprise Content Inventory

## What it does
`list_registered_databases.py` connects to an ArcGIS Server site's Admin REST API, authenticates with a short-lived token, verifies admin privileges, and inventories every registered enterprise geodatabase (EGDB) data store — writing the results to console, JSON, and CSV with **password-masked connection strings**.

## What problem it solves
During enterprise GIS support and server migrations, you constantly need an authoritative answer to "what databases is this server actually registered against?" Clicking through Server Manager is slow and error-prone; this produces a repeatable, auditable inventory in seconds.

## Skills demonstrated
- ArcGIS Server Admin REST API (tokens, `data/findItems`, item details)
- Secure-by-design scripting: `getpass` password entry, a logging filter that redacts passwords/tokens, and masked connection strings in every output
- Structured JSON/CSV reporting
- argparse CLI design and defensive HTTP error handling

## Required packages
- Python 3.9+
- `requests`

## Example usage
```bash
python list_registered_databases.py --server SampleArcGISEnterprise \
    --server-admin-base https://sample-server.example.com:6443/arcgis/admin
```

## Expected inputs
- ArcGIS Server admin base URL and an admin account (password prompted at runtime, never stored).

## Expected outputs
- `out/<server>_egdb_inventory.json` and `out/<server>_egdb_inventory.csv`
- Timestamped log in `logs/` with secrets redacted

## What was sanitized or generalized
- Admin username replaced with `sample_admin`; example URLs use `sample-server.example.com`
- No real server names, database names, or connection strings are included — the original's password-masking and log-redaction behavior is preserved as part of the example
