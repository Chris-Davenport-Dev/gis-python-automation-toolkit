# Templates

Reusable scaffolding for new tools in this toolkit.

Planned contents:

- Script tool skeleton (`arcpy.GetParameterAsText` layout, message helpers, error handling)
- Admin REST API client skeleton (token handling, redacted logging, JSON/CSV output)
- Standard tool README template matching the sections used across `tools/`

Until these land, the cleanest starting points are [`tools/utilities/sde_feature_class_copy.py`](../tools/utilities/sde_feature_class_copy.py) (script tool pattern) and [`tools/enterprise_content_inventory/list_registered_databases.py`](../tools/enterprise_content_inventory/list_registered_databases.py) (REST client pattern).
