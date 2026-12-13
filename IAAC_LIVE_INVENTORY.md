# IAAC live inventory acceptance

The Dec 13 user test confirmed the published federal MapServer endpoint exposes layers 0 Completed, 1 In progress, 2 Terminated and a service max record count of 50,000. The subsequent Windows diagnostic archive confirmed all three layers have identical field definitions, Query capability, OBJECTID, and source fields project_id, project_name_en, province_codes, project_state_en, project_url_en, proponent_en, location_en, description_en and updated_at. The collector now uses those actual field definitions. Actual record retrieval remains untested.

After merge, from the repository root:

```powershell
python gta_iaac_live_inventory.py --results "$env:USERPROFILE\ComIntel_IAAC_Data"
```

Enumerates all object IDs for each layer, compares count, retrieves attributes in batches of at most 100, verifies ID coverage and rechecks IDs. No geometries are downloaded; output contains records whose province_codes contains ON or Ontario, including multi-province records. The actual province-code value format still requires a live sample. Source latitude and longitude attributes are retained. Preserves multiple locations per project ID. No partial baseline replacement or inferred cancellation. A stable ID list does not prove an atomic source snapshot. The observation date is not an announcement date. No verified procurement, no production activation, no publication. The output is a standalone review; daily runner integration requires successful live validation. Synthetic tests only, actual layer query results not verified.
