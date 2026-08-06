import { test, expect } from '../fixtures/pages';

test.describe('Home page', () => {
  test('has the correct title', async ({ page, homePage }) => {
    await homePage.goto();
    await expect(page).toHaveTitle(/Test Automation Demo/);
  });

  test('About link navigates to the about page', async ({ page, homePage }) => {
    await homePage.goto();
    await homePage.aboutLink.click();
    await expect(page.getByRole('heading', { name: 'About' })).toBeVisible();
  });
});
