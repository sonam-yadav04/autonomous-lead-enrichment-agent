# Autonomous Lead Enrichment Agent

A Python pipeline that takes company domains, crawls their public websites with a headless browser, and uses an LLM to produce structured, validated company intelligence.

## What It Extracts

- Company overview (2 sentences)
- Target audience / ideal customer profile
- Public contact emails
- Leadership members (name, role, LinkedIn URL when found on the site)
- Data confidence score (0.0 to 1.0)

## Tech Stack

Python 3.11+, Playwright, BeautifulSoup4, Pydantic, Groq API, python-dotenv, pytest

## Setup

1. Clone the repository:
   ```bash
   git clone https://github.com/sonam-yadav04/autonomous-lead-enrichment-agent.git
   cd autonomous-lead-enrichment-agent
   ```

2. Create and activate a virtual environment:
   ```bash
   python -m venv .venv
   # Windows (PowerShell)
   .venv\Scripts\Activate.ps1
   # macOS / Linux
   source .venv/bin/activate
   ```

3. Install dependencies and the browser:
   ```bash
   pip install -r requirements.txt
   playwright install chromium
   ```

4. Create your `.env` file from the example and add your Groq API key:
   ```bash
   cp .env.example .env
   ```

| Variable | Required | Default |
|---|---|---|
| `GROQ_API_KEY` | Yes | none |
| `GROQ_MODEL` | No | `openai/gpt-oss-120b` |

## Usage

```bash
python run.py
```

Enter comma-separated domains when asked:

```
postman.com, supabase.com, vapi.ai
```

Results are saved to [output/enriched_leads.json](output/enriched_leads.json).

## How It Works

```
domains -> crawl -> extract contacts -> clean text -> LLM -> validate -> JSON
```

| File | Responsibility |
|---|---|
| `run.py` | Reads domains from the command line |
| `app/main.py` | Runs the pipeline and saves results |
| `app/config.py` | Settings and environment variables |
| `app/scraper/browser.py` | Loads pages, handles errors and blocks |
| `app/scraper/crawler.py` | Finds relevant pages and removes boilerplate |
| `app/scraper/content_extractor.py` | Collects emails and LinkedIn URLs |
| `app/processing/text_cleaner.py` | Cleans, deduplicates and trims text |
| `app/extraction/prompts.py` | Prompts and confidence score |
| `app/extraction/llm_extractor.py` | Calls Groq and parses the response |
| `app/extraction/schemas.py` | Pydantic models |
| `app/utils/` | Logging and cost tracking |

### Design Choices

- **Token efficiency:** the LLM receives cleaned text, never raw HTML. Each page gets an equal share of the text budget.
- **Less hallucination:** emails come from the scraper, and LinkedIn URLs are kept only if they appear on the site.
- **Validation:** the model returns JSON, which is checked with Pydantic.
- **Confidence score:** the share of four fields found (overview, audience, emails, leadership). It measures completeness, not accuracy.

## Error Handling

- HTTP errors, timeouts and detected CAPTCHA pages are skipped.
- Website `429` responses are retried, and the Groq client retries rate limits.
- A failure for one company does not stop the others.

## Cost

Token usage and estimated cost are logged per domain. A run on the three test domains cost about $0.0035, estimated at fixed paid-tier prices for `openai/gpt-oss-120b`.

## Tests

```bash
python -m pytest -v
```

25 tests cover the schemas, text cleaner, content extractor, browser error handling and LLM extractor. The browser and Groq are faked, so no network or API key is used.

## Limitations

- Only pages linked from the homepage are discovered, up to 5 pages per company.
- Long pages are trimmed, so some details may be missed.
- The LLM can mistake people quoted on a site, such as customers, for company leaders. Verify names before use.
- CAPTCHA detection relies on common wording and can miss some pages.
- Companies that fail are left out of the output file.
- Each run overwrites the previous output.
- There is no external search for missing LinkedIn profiles.