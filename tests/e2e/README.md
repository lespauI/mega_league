# End-to-end tests

The active Playwright suite uses one Chromium project. Install dependencies and the Chromium browser, then run the current-cycle smoke tests:

```bash
npm ci
npx playwright install chromium
npm run test:e2e:smoke
```

The smoke suite expects a current full build and checks active pages and browser tools. To run the full active E2E suite, use `npm run test:e2e`. Playwright starts a static server at `http://127.0.0.1:8000`; serve the repository root because pages load root CSVs and files under `output/`.

The Roster Cap Tool and Depth Chart were retired on December 19, 2026. Their source and historical checks are preserved in `archive/madden-27/roster-tools-2026-12-19/source.zip` and are not part of active E2E tests. Roster rankings and charts remain active.

If port 8000 is occupied, stop the other server or update `webServer.port` and `use.baseURL` together in `playwright.config.ts`. Traces from retries are available under `test-results/` and can be opened with `npx playwright show-trace <path-to-trace.zip>`.
