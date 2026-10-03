# WirelessChat

Local working implementation of a conversational wrapper for WirelessNerd. This build is not deployed and is not a research-quality certification.

It uses the existing WirelessNerd service for OTP login, acronym detection, cached lookup, source-qualified similarity and article outputs. Durable archive is stored by this wrapper in owner-scoped SQLite. Prior answers never become retrieved evidence. Backend deployment source needs reconciliation before production release.

No production credentials or .env files are included. Paid generation is disabled until a provider-specific budget and release checks are established. Start with `python server.py`; the development service binds localhost only. Tests use fixed synthetic data and no API traffic.
