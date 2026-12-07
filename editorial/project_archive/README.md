# Permanent public project archive

The private lifecycle register (config/lifecycle_50.json, the installed private baseline and config/lifecycle_expansion.json) is a research queue, not publication authorization. Do not copy it, paid research, or internal contact lists into this archive or the Pages artifact.

For each separately reviewed public retention batch:

1. Select records from an already validated public release. Review ongoing rights to display their dated public research after the live release ends. Do not retain records subject to withdrawal or correction.
2. Save the exact original opportunities.json, publication-proof.json and required captures in a uniquely named snapshot folder beside manifest.json. Capture paths must remain relative to that snapshot. Retain only authorized evidence; never commit private or restricted material.
3. Run `python website/validate_public_feed.py --file editorial/project_archive/SNAPSHOT/opportunities.json --editorial editorial/project_archive/SNAPSHOT`.
4. Add a manifest entry with snapshot (folder name), archive_approved_on (ISO date), archive_reviewer (actual reviewer), record_digests (map of explicitly retained public record IDs to validate_public_feed.record_digest(row)). Review the change through a PR. No entry is created automatically.
5. Where an exact lifecycle match is established, record the existing LC identifier and supporting project identity evidence in the internal research dossier. Do not infer links from company names or publish review-only fields.
6. If historical rights or correctness change, add the public record ID to revoked_record_ids and remove/correct any corresponding current feed entry through the usual editorial process. Revocation here governs the historical archive; the current validated feed remains independently controlled. If sensitive material must be removed, follow the repository's data-removal process as well.

The generator uses the newest retained release for a record and prefers any current release version. Expired tenders and stale contacts are not presented as live archive opportunities. The public URL is still based on the original public record ID, not a speculative LC match. Neither the source proof directory nor the lifecycle register is copied into the Pages artifact.

An empty manifest intentionally publishes no extra past releases. Backfilling and daily retention require actual editorial approvals. This is record-level persistence, not a claim that each record is a unique facility or a complete milestone history.
