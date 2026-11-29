<img src="src/trendpost/ui/assets/logo.png" width="88" height="88" alt="TrendPost logo">

# TrendPost — open-source X (Twitter) post generator

[Project overview](https://itspsr.github.io/work/trendpost.html)

![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue) ![License MIT](https://img.shields.io/badge/license-MIT-green) ![Default mode assisted](https://img.shields.io/badge/posting-assisted-teal)

**TrendPost discovers trending topics and turns them into source-linked X (Twitter) drafts with a matching image and alt text.** Run it locally as a Streamlit dashboard or from the Python CLI. The default workflow uses public feeds, a template writer, and a Pillow news card. You can prepare a complete draft without API keys.

![TrendPost dashboard with ranked topics beside the X post composer](docs/studio.png)

[Quick start](#quick-start-in-five-steps-windows-powershell) · [How it works](#how-it-works) · [CLI](#cli-and-output) · [Configuration](#configuration)

[Try the interactive demo](https://itspsr.github.io/trendpost/) · [Browse the demo model](docs/model.mjs)

The browser demo runs locally with three curated stories and a deterministic template model. Choose a story and style, edit the draft, copy alt text and download its news card. To run the demo from a checkout, use `python -m http.server 8000 --directory docs` and open `http://localhost:8000`.

## How it works

1. **Discover.** Fetch recent items from Google Trends, Google News, Hacker News, Wikipedia pageviews and optional Reddit feeds. TrendPost filters by time, groups similar headlines and ranks up to five topics.
2. **Check the evidence.** Open a topic’s score breakdown and source links. Choose the story you want to cover.
3. **Draft.** Generate three variants and a matching image. Review the recommended text, weighted character count and image description. Optional hosted or local models can rewrite the draft or illustrate it.
4. **Publish.** Open the prefilled X composer, attach the downloaded image and add its description. You decide when to post. A separate opt-in API mode supports automatic publishing.

![TrendPost demo showing the ranked feed, generated post and publishing controls](docs/demo.gif)

The walkthrough uses three sample headlines in the running application. The composer and image renderer generate the example shown below.

![TrendPost draft review with source attribution and image description](docs/review.png)

[View the full-size generated news card](docs/example-card.jpg)

## Quick start in five steps (Windows PowerShell)

1. Extract the repository and open PowerShell in the folder containing pyproject.toml.
2. Create an environment with `py -3.11 -m venv .venv`.
3. Install with `.\.venv\Scripts\python.exe -m pip install -e ".[dev]"`.
4. Run `Copy-Item .env.example .env` and `Copy-Item config.example.yaml config.yaml`. The defaults work with empty keys.
5. Launch `.\.venv\Scripts\trendpost.exe ui`. Click **Fetch trends**, choose a topic, then **Generate post**.

On Linux or macOS use `python3 -m venv .venv`, `source .venv/bin/activate`, `python -m pip install -e ".[dev]"`, then `trendpost ui`. Copy the example files with `cp` to customize the defaults.

## CLI and output

```sh
trendpost run --region IN --niche tech --pick auto
trendpost run --region US --niche cricket --niche education --pick 2
```

The ranking and output directory go to stderr. Stdout contains one JSON package. Under `output/YYYY-MM-DD/<run-id>/`, package.json contains the selected text, three variants, recommended index (zero-based), image filename, alt text and source records. image.jpg is ready to attach. Dates are UTC. Each run has its own folder. After UI edits use **Download edited package JSON** to retain the reviewed version.

## Collection and ranking

| Signal | Scope and interpretation |
|---|---|
| Google Trends | Trending Now RSS for India or the US. Global combines these two configured regional feeds. Search interest alone does not establish an event. |
| Google News | English regional top stories plus one search feed per query. Global uses the US English news edition. |
| Hacker News | First 20 top-story IDs, filtered by original submission time. Score reflects votes. |
| Reddit | Opt-in public new-post feeds. Configure permitted subreddits and an identifiable User-Agent with contact details. Disable if your use requires unavailable approval. Stops on rate-limit or access denial. |
| Wikipedia | Previous completed UTC day's English pageviews. Timestamp denotes the end of the measurement interval. The article may be years old. Daily data can arrive late. |
| SerpAPI | Google News search enabled by SERPAPI_KEY. Accepts dated results only and shares the Google News source label. Check your plan. |

Reads use a 15-minute SQLite cache, timeouts and bounded backoff for transient server errors. Only items inside the rolling UTC window survive ranking, including cache hits. Identical records are deduplicated. Title-token Jaccard similarity and fuzzy title sorting group related coverage. OpenAI embeddings are opt-in to avoid unexpected charges.

Score = 100 × weighted sum of four components / sum of weights. Recency decreases linearly to zero at 24 hours. Source diversity saturates at three distinct services. Popularity takes the largest source-normalized log count in the cluster. Niche match is one when the topic contains the tokens of a configured niche. The UI exposes every component. Different feeds can repeat the same publisher. The score measures attention, not truth.

## Configuration

Edit config.yaml in the directory you launch from. Environment variables belong in .env.

| Settings | Behavior |
|---|---|
| region, queries, niches | IN, US or global. Queries drive Google News search. Niches influence rank. |
| subreddits, TRENDPOST_USER_AGENT | Empty list disables Reddit. Example identifier: TrendPost/0.1 (by /u/YOUR_ACCOUNT). |
| safe_mode, weights | Safe mode defaults on. Supply four nonnegative weights with a positive sum. |
| writer, models | template, openai, gemini, anthropic or ollama. Change model IDs to ones your account or local installation supports. |
| tone, language, persona | Informative, witty, professional or Hinglish tone. English, Hindi or Hinglish language. Template mode preserves the original headline with a localized introduction. |
| OPENAI_API_KEY, GEMINI_API_KEY, ANTHROPIC_API_KEY | Read only for a selected integration. Hosted inference may incur charges. |
| OLLAMA_URL | Local Ollama server. Pull the configured model first, e.g. `ollama pull llama3.2`. |
| embeddings_model, vision_model | Optional OpenAI models for semantic clustering and describing actual final JPEG bytes. Empty disables each feature. |
| image, image_models, SD_URL | card, openai, imagen or local. Local expects an AUTOMATIC1111-compatible server started with its API enabled. |
| style, brand, label_ai | Illustration direction, card brand and optional AI label. |
| preferred_hashtags | YAML list, e.g. [Cricket, OpenAI]. Matching tags have priority. |
| mode, X_USER_ACCESS_TOKEN | assisted by default. api requires an OAuth 2.0 user access token with permissions for media and post writes. |

## Publishing

**Assisted (free).** Copy text or open the prefilled X composer. Download and attach the image, click **Add description**, paste the copied alt text and review before clicking **Post**. The intent carries text only. Clipboard buttons require a browser that permits clipboard access on localhost or HTTPS.

**API (paid).** Explicitly set mode to api for the UI publish button or pass `--mode api` to the CLI for automatic publishing. Supply a current user-context token with tweet.read, users.read, tweet.write and media.write permissions. Obtain and refresh the token through your own authorized X app. TrendPost uploads the JPEG, attaches alt text using the media metadata endpoint, then calls POST /2/tweets. An exclusive publish.json receipt prevents repeated attempts on the same package. If the result is uncertain, inspect your account and the receipt before attempting another run. A new CLI invocation generates a new package.

X lists pay-per-use rates of about **$0.015 per post creation**, **$0.200 per post containing a URL** and **$0.005 per media metadata request**. These are individual rates, not a total package price. Verify the current rates, credit balance and permissions for your account before enabling API mode. [X pricing](https://docs.x.com/x-api/getting-started/pricing) · [Developer Console](https://console.x.com)

## Editorial limitations and FAQ

**Are the hashtags trending on X?** Real-time X hashtag rankings are unavailable to this free workflow. Tags come from headline keywords, Google Trends terms and your preferred list. No reach or virality guarantee.

**Can I rely on every generated claim?** Read the linked source. Models receive only the collected feed excerpts and must cite a verbatim supporting passage. Schema and number checks cannot prove a paraphrase is entailed by its evidence. Safe mode uses English and selected Hindi terms and can miss sensitive topics or exclude harmless ones. Flagged topics use an attributed template when safe mode is off.

**How are characters counted?** twitter-text-parser implements weighted counting, including 23-character URLs and recognized emoji sequences. CJK and Devanagari use the configured Unicode ranges, not a universal language multiplier. A source link is included when it fits and always retained separately. Check the live composer for platform changes, especially newly introduced emoji. [X counting rules](https://docs.x.com/fundamentals/counting-characters)

**What happens if an image provider fails?** A 1200×675 JPEG card uses the bundled Noto fonts. Generated artwork uses symbolic prompts with likenesses, trademarks and fake event photography excluded. Review the actual image. Without a vision model, generated alt text describes the intended topic and label. Card alt text includes the displayed headline. Other scripts may need additional font coverage.

**Does it run daily?** Set GitHub Actions repository variable TRENDPOST_DAILY to true. The workflow requests 02:30 UTC (08:00 India time) and uploads a seven-day artifact. Manual workflow dispatch works independently. Run times can be delayed. The workflow forces assisted mode. Check your Actions quota.

## Development

See [extension contracts](docs/extensions.md), [contributing](CONTRIBUTING.md), [security](SECURITY.md), and [verification and publishing](docs/release.md). Application code is MIT licensed. Bundled Noto fonts retain their own license in src/trendpost/imaging/fonts.

## Roadmap

Potential contributions include multilingual safety fixtures, broader regional feeds and native OAuth token renewal.
