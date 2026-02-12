import { test, expect } from '@playwright/test';

test.describe('Dashboard', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/');
  });

  test('should display dashboard title', async ({ page }) => {
    await expect(page.getByRole('heading', { name: 'Dashboard' })).toBeVisible();
  });

  test('should display stats cards', async ({ page }) => {
    await expect(page.getByText('Total Profiles')).toBeVisible();
    await expect(page.getByText('Running')).toBeVisible();
    await expect(page.getByText('Stopped')).toBeVisible();
    await expect(page.getByText('Groups')).toBeVisible();
  });

  test('should show connection status', async ({ page }) => {
    // Wait for the health check to complete
    await page.waitForTimeout(2000);

    // Check for either connected or disconnected status
    const statusIndicator = page.locator('text=/Connected|Connecting|disconnected/i');
    await expect(statusIndicator).toBeVisible();
  });

  test('should display system status section', async ({ page }) => {
    await expect(page.getByRole('heading', { name: 'System Status' })).toBeVisible();
    await expect(page.getByText('Engine Status')).toBeVisible();
    await expect(page.getByText('Activity')).toBeVisible();
  });
});
