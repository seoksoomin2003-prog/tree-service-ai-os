import { test, expect } from '@playwright/test';

test.describe('CRM & Dispatch Workflows', () => {
  test('should navigate to customers page and show empty state or list', async ({ page }) => {
    // Assuming authenticated session is maintained or bypassed in a real test
    // For this e2e, we verify the route is accessible.
    await page.goto('/dashboard/customers');
    
    // Check header
    await expect(page.getByRole('heading', { name: /customers/i })).toBeVisible();
    
    // Check for add customer button
    await expect(page.getByRole('button', { name: /add customer/i })).toBeVisible();
  });

  test('should navigate to jobs and show calendar view', async ({ page }) => {
    await page.goto('/dashboard/jobs');
    
    // Check header
    await expect(page.getByRole('heading', { name: /dispatch & schedule/i })).toBeVisible();
    
    // Check for calendar components
    await expect(page.getByText(/calendar/i, { exact: false })).toBeVisible();
  });

  test('should navigate to quotes page', async ({ page }) => {
    await page.goto('/dashboard/quotes');
    
    // Check header
    await expect(page.getByRole('heading', { name: /quotes/i })).toBeVisible();
    
    // Check for create quote button
    await expect(page.getByRole('button', { name: /create quote/i })).toBeVisible();
  });
});
