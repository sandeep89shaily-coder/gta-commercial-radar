# Free infrastructure and impact assessment sources

- Infrastructure Canada approved projects: https://open.canada.ca/data/en/dataset/beee0771-dab9-4be8-9b80-f8e8b3fdfd9d . CSV and JSON exports, forecast-date exports, data dictionary.
- IAAC assessment inventory: https://open.canada.ca/data/en/dataset/f4c51eaa-a6ca-48b9-a1fc-b0651da20509 . Official ArcGIS REST service listed in catalogue. Catalogue resource metadata is dated 2021; do not assume current records without checking service and live registry.
- Licence/attribution must be verified against each actual resource before external reuse. No public publication.

The snapshot adapter requires an analyst-confirmed CSV export and JSON mapping from canonical field names to exact source headers. Required keys: project_id, name, province. Optional keys: status, recipient, municipality, federal_contribution, total_cost, forecast_start, forecast_end, decision_date, project_url. No mapping is supplied as real schema because remote dictionary/service could not be read. First import is a baseline observation, not new project announcements. Missing IDs are retained for review, not cancelled or removed. Dates of observation are not project event dates. Review overlaps with existing lifecycle IDs before adding any new project. Tests use synthetic fixtures only.
