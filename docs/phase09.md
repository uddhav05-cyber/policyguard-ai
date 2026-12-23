# Phase 09 — evidence workspace

The frontend uses same-origin HTML, CSS and JavaScript, without a paid UI service or separate hosting. The local workspace opens at http://127.0.0.1:8000/workspace/ when running the advanced backend (see Phase 03 and Phase 06).

- Document table, title/digest filter, counts calculated from the indexed document response, PDF or text ingestion.
- Hybrid retrieval and extractive grounded answers; explicit abstention, page and character offset where available.
- Narrow password-policy investigation, source excerpts, human review and saved review notes.
- Light/dark theme, responsive layout, labelled controls and keyboard focus.
- Abort outstanding requests and discard previous session state on disconnect or tenant change. The API key is never stored in localStorage or sessionStorage. This is not production authentication.

## Verification

Run `node --check web/app.js` and `python -m py_compile tests/browser_workspace.py`. For actual browser smoke tests: `pip install playwright`, `python -m playwright install chromium`, then `python tests/browser_workspace.py`. Set CHROMIUM_EXECUTABLE only to use an existing Chromium executable. Fixtures are synthetic: the script checks browser interactions, not PostgreSQL, PDF parsing or inference. A separate GitHub Actions job runs the browser smoke test.

Local browser launch was blocked by the missing Chromium binary; installing Chromium was blocked by the sandbox network. Browser results must be verified in CI before claiming a pass. The preceding CI run 50132368073 passed the backend test job, Ruff and Bandit; pip-audit reported 10 findings against Starlette 0.50.0 (five distinct IDs in the log, each repeated). Dependency remediation and full live model / integration tests remain outstanding. Do not expose this demo publicly. AWS resources have not been provisioned.
