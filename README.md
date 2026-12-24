# Autonomous Lead Enrichment Agent

A modular Python application that accepts a list of company domains, crawls their public websites, extracts clean textual content, and uses an LLM (via the Groq API) to generate validated, structured company intelligence.

## Project Objectives

Given a list of target company domains, the agent automates public web research and outputs structured JSON intelligence containing:
- **Company overview** (2 concise sentences)
- **Target audience / Ideal Customer Profile (ICP)**
- **Public contact email addresses**
- **Key leadership / team members** (name, role, LinkedIn URL)
- **Data confidence score** (`0.0`–`1.0`)

## Tech Stack

- **Python 3.11+**
- **Playwright** — headless browser automation for JavaScript-rendered websites
- **BeautifulSoup4** — HTML parsing and content/metadata extraction
- **Pydantic** — strict schema definition and structured output validation
- **Groq API** — fast LLM inference (abstracted behind a modular extractor)
- **python-dotenv** — environment variable management
- **Pytest** — automated unit testing

## Setup Instructions

1. **Clone the repository and navigate to the project root:**
   ```bash
   cd autonomous-lead-enrichment-agent
   ```

2. **Create and activate a virtual environment (Python 3.11+):**
   ```bash
   python -m venv .venv
   # Windows (PowerShell)
   .venv\Scripts\Activate.ps1
   # macOS / Linux
   source .venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Install Playwright browser binaries:**
   ```bash
   playwright install chromium
   ```

5. **Configure environment variables:**
   Copy `.env.example` to `.env` and add your Groq API key:
   ```bash
   cp .env.example .env
   ```

6. **Run the application / tests (once implemented):**
   ```bash
   python run.py
   pytest
   ```

## Planned Execution Flow

1. **Configuration & Input**: `run.py` invokes `app/main.py`, which loads settings from `app/config.py` and accepts the target list of company domains.
2. **Browser & Crawling**: `app/scraper/browser.py` manages a Playwright browser session, while `app/scraper/crawler.py` visits each domain's homepage and discovers high-signal internal pages (e.g., `/about`, `/team`, `/leadership`, `/contact`, `/customers`).
3. **Content Extraction**: `app/scraper/content_extractor.py` parses rendered HTML with BeautifulSoup4 to extract main body text, `mailto:` links, and LinkedIn profile URLs while stripping boilerplate tags (`<script>`, `<style>`, navigation/footer noise).
4. **Text Processing**: `app/processing/text_cleaner.py` normalizes whitespace, deduplicates repeated sections across crawled pages, and trims content to fit within LLM context limits.
5. **LLM Extraction & Validation**: `app/extraction/llm_extractor.py` combines cleaned text with templates from `app/extraction/prompts.py`, queries the Groq API, and validates the response against Pydantic models in `app/extraction/schemas.py`.
6. **Observability & Output**: `app/utils/logger.py` records pipeline progress, `app/utils/cost_tracker.py` tracks token usage/cost, and validated lead profiles are saved to `output/`.
