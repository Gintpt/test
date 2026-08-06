# test-automation

Playwright end-to-end test automation suite.

## Getting started

```bash
npm install
npx playwright install --with-deps   # download browser binaries
npm test
```

## Scripts

| Script | Purpose |
| --- | --- |
| `npm test` | Run the full suite headless across Chromium, Firefox, and WebKit |
| `npm run test:headed` | Run with visible browser windows |
| `npm run test:ui` | Open Playwright's interactive UI mode |
| `npm run test:debug` | Run with the Playwright inspector |
| `npm run report` | Open the last HTML report |
| `npm run codegen` | Launch Playwright's codegen recorder |
| `npm run lint` / `npm run format` | ESLint / Prettier |
| `npm run typecheck` | `tsc --noEmit` |

## What's under test

By default the suite starts a small local static app (`public/`) via
`scripts/serve.mjs` and tests against it — no external network access
required. Set `BASE_URL` to point the suite at a different app instead
(the local server is skipped automatically when `BASE_URL` is set):

```bash
BASE_URL=https://staging.example.com npm test
```
