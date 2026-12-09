# Path B: Integrate Firecrawl Into an App

Install build skills with `firecrawl setup build` before continuing.

Use this when you're building an application, agent, or workflow that calls the Firecrawl API from code — meaning the integration will run inside the user's product (a web app, backend service, script, agent loop, or pipeline) rather than from the agent's own terminal session.

This is the key difference from Path A: Path A uses MCP tools or CLI commands during the current session to fetch data for the agent itself. Path B writes code that will keep running long after the agent stops, using `FIRECRAWL_API_KEY` from the project's `.env` or runtime config and the matching Firecrawl SDK in the project's language.

Choose the project mode before writing code:

- Fresh project → pick the stack, install the SDK, add env vars, and run a smoke test
- Existing project → inspect the repo first, then integrate Firecrawl where the project already handles APIs and secrets

If you already have a key, save it to the project's environment (`FIRECRAWL_API_KEY=fc-...`), then hand off to the build skill that fits the step:

- `firecrawl-build` for the overall build workflow and endpoint routing
- `firecrawl-build-onboarding` for auth and project setup (API key, SDK install, smoke test)
- `firecrawl-build-scrape` when the feature scrapes a known URL
- `firecrawl-build-search` when the feature starts with a query and discovers pages
- `firecrawl-build-interact` when the feature needs clicks, forms, or navigation after a scrape

The required question in the build path is:

- What should Firecrawl do in the product?

Use the answer to route to `/search`, `/scrape`, `/interact`, `/parse`, `/crawl`, `/map`, `/monitor` (recurring change detection with webhook/email notifications), or the research index (`/search/research/*`), then run one real Firecrawl request as a smoke test.

If you do not have a key yet, do Path D first.

---

# Path C: Repeatable Deliverables

Use this when the goal is a finished artifact powered by Firecrawl web data — a research brief, SEO audit, QA report, lead list, knowledge base, competitive intel digest, or a cloned design system — not raw web extraction and not product-code integration.

Workflow skills infer from context first and only ask short clarifying questions when an input would block the work. They also call out independently parallelizable units so sub-agents can fan out across competitors, pages, or sources.

Start with the umbrella `firecrawl-workflows` skill — it inspects the user's request and routes to the right workflow (research, SEO, lead gen, QA, knowledge base, design clone, and others). If the agent already knows which workflow to run, hand off to that workflow skill directly.

The full skill list lives in the [workflows repo](https://github.com/firecrawl/firecrawl-workflows).

Default flow for workflow deliverables:

1. confirm the workflow and final artifact with the user
2. collect web evidence with Firecrawl MCP tools, using the CLI when MCP is unavailable or lacks the needed capability
3. save or cite source evidence so claims are traceable
4. run independent research units in parallel when available
5. synthesize findings into the requested deliverable
6. include a short "rerun inputs" block when the workflow could be automated

If the underlying web work fails or the request shifts to "wire Firecrawl into product code," switch to Path A or Path B.
