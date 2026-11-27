# Reporting security issues

Report vulnerabilities privately through the repository Security tab when private reporting is enabled, or contact a maintainer privately. Include affected versions and sanitized reproduction steps. Never attach a real credential.

Keep local keys in the ignored .env file. For hosted runs use encrypted secrets. If a key leaks, revoke it at the provider, rotate it and review usage. Removing a commit alone does not revoke a credential. Run the UI on localhost or behind authenticated access. Anyone with access to an API-mode UI can spend the configured account's credits. Use local model endpoints you control. Public source titles and summaries are sent to explicitly selected model providers. Network debug logging can contain request parameters and should remain disabled.
