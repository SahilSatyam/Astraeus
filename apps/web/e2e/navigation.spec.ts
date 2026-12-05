import { test, expect, type Page } from '@playwright/test';

const IS_READ_ONLY_DEMO = ['true', '1', 'yes', 'on'].includes(
  (process.env.ASTRAEUS_READ_ONLY_DEMO ?? '').trim().toLowerCase(),
);

async function ensureAuthenticated(page: Page) {
  await page.goto('/');
  if (page.url().includes('/login')) {
    await page.locator('input[type="text"]').fill(process.env.AUTH_USERNAME || 'operator');
    await page.locator('input[type="password"]').fill(process.env.AUTH_PASSWORD || 'astraeus');
    await page.getByRole('button', { name: 'Sign In' }).click();
    await page.waitForURL(/\/$/);
  }
}

test.describe('Authentication & Login', () => {
  test('unauthenticated root redirects to /login and renders login form', async ({ page }) => {
    if (IS_READ_ONLY_DEMO) {
      await page.goto('/login');
    } else {
      await page.goto('/');
      await expect(page).toHaveURL(/\/login/);
    }

    await expect(page.getByText('Operator Terminal')).toBeVisible();
    await expect(page.locator('input[type="text"]')).toBeVisible();
    await expect(page.locator('input[type="password"]')).toBeVisible();
    await expect(page.getByRole('button', { name: 'Sign In' })).toBeVisible();
  });

  test('can sign in with default operator credentials', async ({ page }) => {
    await ensureAuthenticated(page);
    await expect(page).toHaveURL(/\/$/);
    await expect(page.getByText('Astraeus Research Terminal')).toBeVisible();
  });
});

test.describe('Navigation', () => {
  test('home page loads with correct title', async ({ page }) => {
    await ensureAuthenticated(page);
    await expect(page).toHaveTitle('Astraeus — Research Terminal');
    await expect(page.getByText('Astraeus Research Terminal')).toBeVisible();
  });

  test('sidebar navigation works across surviving routes', async ({ page }) => {
    await ensureAuthenticated(page);

    // Verify all sidebar links resolve to surviving routes
    const sidebarLinks = await page.locator('aside nav a').evaluateAll((anchors) =>
      anchors.map((a) => a.getAttribute('href')),
    );
    expect(sidebarLinks).toEqual(['/', '/data-health']);

    // Navigate to Data Health
    await page.getByRole('link', { name: 'Data Health' }).first().click();
    await expect(page).toHaveURL(/\/data-health$/);
    await expect(page.getByRole('heading', { name: 'Data Health' })).toBeVisible();

    // Navigate back to Overview
    await page.getByRole('link', { name: 'Overview' }).click();
    await expect(page).toHaveURL(/\/$/);
    await expect(page.getByText('Astraeus Research Terminal')).toBeVisible();
  });

  test('command palette opens with Ctrl+K and closes with Escape', async ({ page }) => {
    await ensureAuthenticated(page);
    await page.keyboard.press('Control+k');
    await expect(page.getByPlaceholder('Type a command or search...')).toBeVisible();
    await page.keyboard.press('Escape');
    await expect(page.getByPlaceholder('Type a command or search...')).not.toBeVisible();
  });

  test('status bar shows connection state', async ({ page }) => {
    await ensureAuthenticated(page);
    await expect(page.getByText(/Connected|Disconnected/)).toBeVisible();
  });

  test('deleted /approve route returns 404', async ({ page }) => {
    await ensureAuthenticated(page);
    const response = await page.goto('/approve');
    expect(response?.status()).toBe(404);
  });
});
