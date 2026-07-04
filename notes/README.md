# Notes

Design notes and roadmap for the toolkit.

## Roadmap

- Add a pandas-based Excel reporting example (styled workbook output from geodatabase queries)
- Add sanitized examples of hosted-content auditing against ArcGIS Online / Portal
- Add sample input data for the archiving and district-refresh workflows
- Fill out `templates/` with the script tool and REST client skeletons

## Sanitization checklist (applied to every tool here)

1. No server names, machine names, or internal URLs — samples only
2. No usernames, passwords, tokens, or connection files (`.sde` / `.ags`)
3. No real database, schema, or feature class names
4. No internal file or UNC paths
5. No real agency data — sample data is fictional
6. Logic preserved; environment details generalized; a "What was sanitized" section in each tool README
