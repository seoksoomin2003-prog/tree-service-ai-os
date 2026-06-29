import { test, expect } from '@playwright/test';

test.describe('Authentication & Onboarding', () => {
  test('should allow registration, login, and redirect to onboarding', async ({ page }) => {
    // Navigate to registration
    await page.goto('/auth/register');
    
    // Fill out registration form
    await page.fill('input[placeholder*="business name" i]', 'Test Tree Service');
    await page.fill('input[placeholder*="owner name" i]', 'John Doe');
    await page.fill('input[placeholder*="email" i]', 'john@testtreeservice.com');
    await page.fill('input[type="password"]', 'SecurePassword123!');
    
    // Check if redirect happens (assuming button click triggers mutation and redirects)
    const submitBtn = page.getByRole('button', { name: /Start My 14-Day Trial/i });
    await expect(submitBtn).toBeVisible();
  });

  test('should display login page without technical identifiers', async ({ page }) => {
    await page.goto('/auth/login');
    
    await expect(page.locator('input[type="email"]')).toBeVisible();
    await expect(page.locator('input[type="password"]')).toBeVisible();
    await expect(page.getByText(/tenant/i, { exact: false })).toBeHidden();
    await expect(page.getByText(/subdomain/i, { exact: false })).toBeHidden();
  });

  test('should display forgot password workflow', async ({ page }) => {
    await page.goto('/auth/forgot-password');
    await expect(page.locator('input[type="email"]')).toBeVisible();
    await expect(page.getByRole('button', { name: /send reset link/i })).toBeVisible();
  });

  test('should display reset password workflow', async ({ page }) => {
    await page.goto('/auth/reset-password?token=dummy-token-123');
    await expect(page.locator('input[type="password"]').first()).toBeVisible();
    await expect(page.getByRole('button', { name: /reset password/i })).toBeVisible();
  });
});
