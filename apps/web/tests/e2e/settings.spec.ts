import { test, expect } from '@playwright/test';

test.describe('Settings Workflows', () => {
  test('should load company settings', async ({ page }) => {
    await page.goto('/dashboard/settings/company');
    
    // Check header
    await expect(page.getByRole('heading', { name: /company profile/i })).toBeVisible();
    
    // Form fields
    await expect(page.getByLabel(/business name/i)).toBeVisible();
  });

  test('should load users and roles', async ({ page }) => {
    await page.goto('/dashboard/settings/users');
    
    // Check header
    await expect(page.getByRole('heading', { name: /users & roles/i })).toBeVisible();
    
    // Invite button
    await expect(page.getByRole('button', { name: /invite user/i })).toBeVisible();
  });

  test('should load api keys', async ({ page }) => {
    await page.goto('/dashboard/settings/apikeys');
    
    // Check header
    await expect(page.getByRole('heading', { name: /api keys/i })).toBeVisible();
    
    // Create Key button
    await expect(page.getByRole('button', { name: /generate key/i })).toBeVisible();
  });

  test('should load billing & subscriptions', async ({ page }) => {
    await page.goto('/dashboard/settings/billing');
    
    // Check header
    await expect(page.getByRole('heading', { name: /billing & subscription/i })).toBeVisible();
    
    // Subscription plan cards
    await expect(page.getByText(/current plan/i, { exact: false })).toBeVisible();
  });
});
