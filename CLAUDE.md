# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

A Playwright end-to-end test automation suite (TypeScript) at the repo
root, plus (in `regression-selector/`) a separate Python/FastAPI service
implementing the "Regression Test Candidate Selection — MVP" technical
design spec: a Knowledge Graph (Neo4j) of releases/changes/requirements/
components/tests with explainable, deterministic scoring that ranks which
regression tests are worth running for a given release change. The two are
independent — the Playwright suite has no application source of its own
beyond a tiny static demo app (`public/`) that serves as a stand-in "app
under test," and the regression-selector service does not depend on it.
See `regression-selector/README.md` for that service's setup and commands.

## Commands

```bash
npm install
npx playwright install --with-deps   # one-time: download browser binaries

npm test                  # run full suite headless, all 3 browsers
npm run test:headed       # same, with visible browser windows
npm run test:ui           # Playwright's interactive UI mode
npm run test:debug        # run with the Playwright inspector
npm run report            # open the last HTML report

npm run lint              # eslint .
npm run format             # prettier --write .
npm run typecheck          # tsc --noEmit
```

Run a single test file or test:

```bash
npx playwright test tests/home.spec.ts
npx playwright test -g "About link navigates to the about page"
npx playwright test --project=chromium   # restrict to one browser
```

## Architecture

- **`playwright.config.ts`** — single source of truth for how/what gets
  tested. By default it starts `scripts/serve.mjs` (a dependency-free
  static file server for `public/`) as a Playwright `webServer` and points
  `baseURL` at it, so `npm test` works offline with no external app
  required. Set `BASE_URL` to test a real running app instead — when
  `BASE_URL` is set, the local `webServer` is skipped entirely (see the
  ternary in the config).
- **`pages/`** — Page Object classes (one per page/screen under test).
  Specs should not contain raw selectors; add locators and page actions to
  a Page Object instead.
- **`fixtures/pages.ts`** — extends Playwright's base `test` with
  page-object fixtures (e.g. `homePage`) so specs request `{ page,
  homePage }` rather than constructing Page Objects themselves. Add one
  fixture per Page Object as the suite grows, and import `test`/`expect`
  from this file in specs (not directly from `@playwright/test`).
- **`tests/`** — spec files, `*.spec.ts`.
- **`public/` + `scripts/serve.mjs`** — the local fixture app used as the
  default test target. Treat this as disposable/placeholder; replace or
  extend it if the suite starts targeting a real application.

## Conventions

- Retries and worker parallelism are CI-aware (`process.env.CI`): 2 retries
  / 1 worker on CI, 0 retries / auto workers locally.
- Traces, screenshots, and video are captured only on failure/retry
  (`trace: 'on-first-retry'`, `screenshot: 'only-on-failure'`,
  `video: 'retain-on-failure'`).
- ESLint uses the flat config format (`eslint.config.js`) with
  `typescript-eslint` and `eslint-plugin-playwright`'s recommended rules
  applied to `tests/**/*.ts`.
