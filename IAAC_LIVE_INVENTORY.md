# IAAC live inventory acceptance

The Dec 13 user test confirmed the published federal MapServer endpoint exposes layers 0 Completed, 1 In progress, 2 Terminated and a service max record count of 50,000. Individual layer fields and query capability remain untested. Candidate field names come from the related agency ArcGIS layer schema: https://services7.arcgis.com/QYrjIhqJ1hspeYVW/arcgis/rest/services/IAAC_Assessments_InProgress_EN/FeatureServer/layers . Validate against the actual MapServer layer before any query.

After merge, from the repository root:

```powershell
python gta_iaac_live_inventory.py --results "$env:USERPROFILE\ComIntel_IAAC_Data"
```

Enumerates all object IDs for each layer, compares count, retrieves attributes in batches of at most 100, verifies ID coverage and rechecks IDs. No geometries are downloaded; output contains Ontario records only. Preserves multiple locations per project ID. No partial baseline replacement or inferred cancellation. A stable ID list does not prove an atomic source snapshot. The observation date is not an announcement date. No verified procurement, no production activation, no publication. The output is a standalone review; daily runner integration requires successful live validation. Synthetic tests only, actual layer query results not verified.
