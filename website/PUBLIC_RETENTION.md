# Minimum public opportunity count

Show all eligible latest-five-day Toronto records, then the newest approved older research until 50 are displayed or eligible inventory is exhausted. Preserve original source dates. Exclude known terminal stages and tenders with past, same-day or unclear deadline dates. Research is not a verified open contract.

Future releases must merge reviewed additions into the prior approved inventory by record ID, retain minimum_records: 50, keep proof/capture and map metadata, and explicitly remove revoked records. Do not prune merely because a record is older than five days. Use:

    python website/retain_public_feed.py --previous previous-approved.json --incoming newly-approved.json --out website/data/opportunities.json

Use --remove-id ID (repeatable) to remove revoked or superseded records. Run validation and tests before deployment. If inventory is exhausted, show the true count; never fabricate records.
