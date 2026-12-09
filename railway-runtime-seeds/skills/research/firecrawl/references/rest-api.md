# Path E: Use Firecrawl Without Installing Anything

Use this when you don't want to install a CLI or skills package. This works for both use cases:

- Live web work — an agent calling the API directly for search, scrape, or interact during a session
- Building with Firecrawl — integrating the REST API into app code

You still need an API key. Three ways to get one:

- Human pastes it in — if you already have a key, just set `FIRECRAWL_API_KEY=fc-...` in your environment or pass it directly
- Automated flow — do Path D to walk the human through browser auth and receive the key automatically
- Stripe Projects — in a project on the Stripe CLI, run `stripe projects add firecrawl/api --name firecrawl` and `stripe projects env --pull`; see https://docs.firecrawl.dev/integrations/stripe-projects

If the human is completely unable to sign up or authorize a key right now, Path F covers search, scrape, interact, parse, and the research index on the keyless free tier (rate-limited). Prefer getting a key whenever possible: an account gives higher limits and the full set of endpoints, so move to one as soon as it is available.

Base URL: `https://api.firecrawl.dev/v2`
Auth header: `Authorization: Bearer fc-YOUR_API_KEY`

## Available endpoints

- `POST /search` — discover pages by query, returns results with optional full-page content
- `POST /scrape` — extract clean markdown from a single URL, including public document URLs (PDF, DOCX, etc.)
- `POST /interact` creates a standalone browser session. To run clicks, forms, or navigation against a scraped page, call `POST /scrape/{scrapeId}/interact` with a prompt or code
- `POST /parse` — upload a local or non-public document as multipart/form-data (PDF, DOCX, DOC, ODT, RTF, XLSX, XLS, HTML; up to 50 MB) and get back markdown, JSON, HTML, links, images, or a summary. Use `/scrape` instead when the document has a public URL
- `POST /monitor` creates a recurring check that watches known pages (scrape targets), a whole site crawl (crawl targets), or web-wide search results (search targets), diffs each check against the last snapshot, optionally judges changes against a plain-language goal, and notifies by webhook or email. Slack notifications are configured separately in the monitoring dashboard. `GET /monitor` lists monitors; `GET /monitor/{id}/checks` returns page-level results
- `GET /search/research/papers` searches a purpose-built scientific paper index by natural-language query; `GET /search/research/papers/{id}` inspects metadata or (with query) returns the top full-text passages; `GET /search/research/papers/{id}/similar` expands to related papers, citers, or references
- `GET /search/developer` searches GitHub issues, merged pull requests, READMEs, and documentation sites for coding questions
- Alexandria data providers use `/search` and `/scrape`. `POST /search` with `sources: ["alexandria"]` discovers tools for free. `POST /scrape` with `alexandria: {provider, capability, options}` and no url executes a tool at its listed price. See https://docs.firecrawl.dev/features/alexandria
- `POST /support/ask` diagnoses a failing Firecrawl call. Pass `{ question }` and include the job ID in the question when available; it returns a prose answer plus machine-readable fixParameters. Requests are scoped to your team through the bearer key

## Documentation and references

The API docs are the source of truth for request/response schemas, parameters, and SDKs:

- API reference: https://docs.firecrawl.dev/api-reference/v2-introduction
- Skills repo (for agent integration patterns): https://github.com/firecrawl/skills

Verified on the Hermes host: `POST /v2/search` with `{"query": ..., "limit": 3, "sources": ["news"]}` and `POST /v2/scrape` with `{"url": ..., "formats": ["markdown"], "onlyMainContent": true}` both return HTTP 200 with the Bearer key from `/data/.hermes/.env`.

---

# Path F: Keyless Free Tier (Fallback)

Use this when you need Firecrawl right now and cannot obtain an API key, for example when the human is not available to sign up. The keyless free tier lets you search, scrape, interact, and parse without an API key from any client (MCP, CLI, SDK, or plain HTTP). It is rate-limited, and calls from some networks (VPNs, proxies) are refused, so use it as a fallback rather than the default.

- MCP: point any MCP-compatible client at `https://mcp.firecrawl.dev/v2/mcp`
- CLI: run `npx -y firecrawl-cli@latest` and use scrape, search, interact, or parse with no login
- API: call `/v2/search`, `/v2/scrape`, `/v2/parse`, and the research index endpoints (`/v2/search/research/*`) without an Authorization header

Search, scrape, interact, parse, and the research index are available keyless. Alexandria providers, crawl, map, monitor, extract, batch scrape, agent, and other endpoints still require an account.

Prefer a free account when the human can sign up: do Path D to get an account or API key, which unlocks higher limits and the full set of endpoints. If the keyless free tier refuses a call (rate limit, or a network it does not accept), do Path D; for MCP, reconnect through OAuth at `https://mcp.firecrawl.dev/v2/mcp-oauth`, and for the CLI, run `firecrawl login --browser`.
