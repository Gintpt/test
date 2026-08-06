import { type Locator, type Page } from '@playwright/test';

/**
 * Page Object for the demo app's home page (public/index.html).
 * Add one class per page/screen under test; keep selectors and
 * page-specific actions here instead of inline in specs.
 */
export class HomePage {
  readonly page: Page;
  readonly aboutLink: Locator;

  constructor(page: Page) {
    this.page = page;
    this.aboutLink = page.getByRole('link', { name: 'About' });
  }

  async goto() {
    await this.page.goto('/');
  }
}
