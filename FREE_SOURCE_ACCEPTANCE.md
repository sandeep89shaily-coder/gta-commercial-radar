# Live acceptance pilot (Windows)

After the acceptance PR and the endpoint diagnostic PR #484 have merged, update the existing Radar checkout. From PowerShell at the repository root:

```powershell
.\RUN_FREE_SOURCE_ACCEPTANCE.bat "$env:USERPROFILE\ComIntelAcceptance"
```

This runs the eight federal Atom feeds and official infrastructure/assessment endpoint diagnostics. The SEC six-issuer pilot is optional: set SEC_USER_AGENT to "ComIntel <monitored real contact email>" first. The pilot is not the daily 459-ticker scan. It does not download the multi-GB grants CSV, enable production, invoke paid AI or publish. Use a private directory outside the repository. Review FREE_SOURCE_ACCEPTANCE_STATUS.json and individual source outputs. A held source or zero candidate count does not prove there are no projects. Do not send raw provider credentials or personal information. If PR #484 has not merged, endpoint diagnostics report an import hold. No live pilot has been performed by this commit.
