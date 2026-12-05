import { test, expect } from '@playwright/test';

test.describe('Navigation', () => {
  test('home page loads with correct title', async ({ page }) => {
    await page.goto('/');
    await expect(page).toHaveTitle('Astraeus — Research Terminal');
    await expect(page.getByText('Astraeus Research Terminal')).toBeVisible();
  });

  test('sidebar navigation works', async ({ page }) => {
    await page.goto('/');

    // Navigate to recommendations
    await page.getByRole('link', { name: 'Approve' }).click();
    await expect(page.getByText('Recommendations')).toBeVisible();

    // Navigate to backtests
    await page.getByRole('link', { name: 'Backtests' }).click();
    await expect(page.getByText('Backtests')).toBeVisible();

    // Navigate to data health
    await page.getByRole('link', { name: 'Data Health' }).click();
    await expect(page.getByText('Data Health')).toBeVisible();
  });

  test('command palette opens with Ctrl+K', async ({ page }) => {
    await page.goto('/');
    await page.keyboard.press('Control+k');
    await expect(page.getByPlaceholder('Type a command or search...')).toBeVisible();
  });

  test('command palette closes with Escape', async ({ page }) => {
    await page.goto('/');
    await page.keyboard.press('Control+k');
    await expect(page.getByPlaceholder('Type a command or search...')).toBeVisible();
    await page.keyboard.press('Escape');
    await expect(page.getByPlaceholder('Type a command or search...')).not.toBeVisible();
  });

  test('status bar shows connection state', async ({ page }) => {
    await page.goto('/');
    await expect(page.getByText('Disconnected')).toBeVisible();
  });
});

test.describe('Recommendations', () => {
  test('page loads with date and empty state', async ({ page }) => {
    await page.goto('/approve');
    await expect(page.getByText('Recommendations')).toBeVisible();
    await expect(page.getByText('Pipeline Output')).toBeVisible();
    await expect(page.getByText('Decision')).toBeVisible();
  });
});
