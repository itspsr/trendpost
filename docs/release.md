# Windows setup and verification

From the extracted repository in PowerShell:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
Copy-Item .env.example .env
Copy-Item config.example.yaml config.yaml
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\trendpost.exe run --region IN --niche tech --pick auto
.\.venv\Scripts\trendpost.exe ui
```

## Manual checks

- Start with empty keys. Fetch trends and compare UTC dates, sources, links and ranking components.
- Pick a topic, generate variants and compare the recommended text with the source. Inspect the downloaded image and verify the displayed headline matches the description.
- Type Hindi, an emoji family and a long URL. Cross-check the counter against X. Exceed 280 and check that the composer action disappears.
- Edit the text and alt text. Compare the clipboard, downloaded JSON and prefilled X composer. Attach the image and paste its description.
- Select a hosted writer without its key. Check the setup message. Select an unavailable image backend and confirm the branded card fallback.
- Run twice. Look for distinct output folders and reuse of cache entries. Run CI on Windows and Linux.
- Run the daily workflow manually and download its artifact. For paid publishing, verify permissions and rates, use an authorized test account and inspect the posted image description and publish receipt.

## Publish the repository

Install Git and GitHub CLI, sign into your own account, then run in the repository root:

```powershell
git init -b main
git add .
git diff --cached --stat
git commit -m "Release TrendPost source-linked X drafting tool"
gh auth login
gh repo create TrendPost --public --source=. --remote=origin --push
```

The repository name must be available in your account. Confirm .env and runtime output are absent from staged files. Enable Actions and optionally set TRENDPOST_DAILY. Verify model availability, inference pricing, region coverage, quotas, source permissions and current X billing on your account.
