# Path A: Live Web Tools — full detail

Use this when you need web data during your work: searching the web, scraping known URLs, interacting with live pages, crawling docs, mapping a site, parsing local documents, searching research papers, or monitoring pages for changes.

Prefer the working Firecrawl MCP tools available in the active harness. Use the CLI when MCP is unavailable or does not expose the capability the task needs. A denied operation or exhausted account limits are not reasons to bypass the same restriction through the CLI.

For CLI work, hand off to the relevant skill:

- `firecrawl` for the overall command workflow
- `firecrawl-search` when you need search first
- `firecrawl-scrape` when you already have a URL
- `firecrawl-interact` when the page needs clicks, forms, or login
- `firecrawl-agent` for autonomous multi-page extraction into structured JSON when a scrape or crawl is not enough
- `firecrawl-crawl` for bulk extraction
- `firecrawl-map` for URL discovery
- `firecrawl-download` to save a site or section as local files for offline use. It uses the experimental `firecrawl x download` command
- `firecrawl-parse` when the source is a local file (PDF, DOCX, DOC, ODT, RTF, XLSX, XLS, HTML) — `firecrawl parse ./report.pdf -o .firecrawl/report.md` converts it to clean markdown, with `-S` for an AI summary or `-Q` to answer a question from the doc. Public document URLs go through `firecrawl scrape` instead
- `firecrawl-monitor` when the user wants to be notified when something changes. `firecrawl monitor create` sets up recurring checks (cron or natural-language schedules like `"every 30 minutes"`) that diff each page, run an AI judge against a plain-language `--goal` to filter noise, and notify by webhook or email. Slack notifications are configured separately in the monitoring dashboard. Prefer this over repeated one-off scrapes whenever the same URL needs checking more than once
- `firecrawl-research-index` for scientific and engineering research — `firecrawl research search-papers`, `inspect-paper`, `read-paper`, and `related-papers` search a purpose-built paper index (metadata, full-text passages, citation expansion)
- `firecrawl-developer-index` for Firecrawl API, CLI, and how-to questions — `firecrawl developer "<question>"` searches current documentation, READMEs, GitHub issues, and merged pull requests
- `firecrawl-alexandria` when the task needs structured records from a catalogued data provider instead of scraped pages. See Alexandria data providers below

Default flow for live web work:

1. start with search when you need discovery
2. move to scrape when you have a URL
3. use interact only when the page needs clicks, forms, or login
4. use parse when the source is a local file instead of a URL
5. use monitor when the request implies recurrence or notifications ("alert me when", "track this page") rather than a one-time read
6. if a Firecrawl job fails or returns unexpected output, run `firecrawl doctor <job-id>` instead of guessing

## Alexandria data providers

Alexandria powers Firecrawl and catalogues data providers and workflows. The connection you set up in Install already includes it. Providers return typed, sourced records through published contracts. Prefer a provider when the task needs the same fields across several entities, exact figures or timestamps, provenance, or many records. Use web results when they already answer the question.

```bash
# Discover tools (free). Plain `firecrawl search` returns web results and matching tools.
firecrawl search alexandria '<data you need>'
firecrawl find-tools <url>

# Inspect the selected contract (free)
firecrawl list <provider> <capability> --pretty

# Execute the tool (billed at its listed price)
firecrawl scrape <provider>/<capability> --options '<JSON matching the contract>'
```

- Alexandria providers need a signed-in Firecrawl connection: a connector, MCP OAuth, a CLI login or an API key. The keyless free tier covers search, scrape, interact, parse and the research indexes, not Alexandria providers, so if a keyless call is refused, connect Firecrawl as Install describes.
- A tool match is not executed data. Use the provider and capability IDs that discovery returns, and send the exact inputs that the contract declares.
- Check each `data.alexandria[]` result for an error, not only the outer success flag.
- If no tool covers the task, continue with web search, scrape, or `firecrawl-agent`.
- A `THIRD_PARTY_DATA_TERMS_REQUIRED` error means an organization admin must accept the provider's terms. Give the human the `requiresAction.url`. A data request does not authorize acceptance.
- Feedback is optional. To report how the catalogue served the task, send at most one `firecrawl alexandria feedback` per website after the task. It is free.

Through MCP, use `firecrawl_search` with `sources: ["alexandria"]`, `firecrawl_find_tools`, and `firecrawl_scrape` with an alexandria body and no url. Full Alexandria usage for agents: https://alexandria.firecrawl.dev/skills.md. Docs: https://docs.firecrawl.dev/features/alexandria

If the task becomes "wire Firecrawl into product code," switch to Path B.
