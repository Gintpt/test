import { test as base } from '@playwright/test';
import { HomePage } from '../pages/HomePage';

/**
 * Extends the base Playwright test with page-object fixtures so specs
 * can request `homePage` directly instead of constructing it themselves.
 * Add one fixture per page object as the suite grows.
 */
export const test = base.extend<{ homePage: HomePage }>({
  homePage: async ({ page }, use) => {
    await use(new HomePage(page));
  },
});

export { expect } from '@playwright/test';
