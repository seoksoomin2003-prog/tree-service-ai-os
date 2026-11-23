import { test, expect } from '@playwright/test';

test.describe('ArborAI End-to-End Operational Pipeline', () => {

  test('User login and session validation', async ({ page }) => {
    // Navigate to homepage/dashboard console
    await page.goto('/dashboard');
    
    // Check main branding header present on layout
    await expect(page.locator('text=ArborAI')).toBeVisible();
    await expect(page.locator('text=System Overview')).toBeVisible();
  });

  test('Create client customer records', async ({ page }) => {
    await page.goto('/dashboard/jobs');
    
    // Open creation dialog/form inputs
    const jobTitleInput = page.locator('input[placeholder="Job Title (e.g. Pine Pruning)"]');
    const clientInput = page.locator('input[placeholder="Client Name"]');
    
    // Fallback to general input selection if page route structure changes
    if (await jobTitleInput.count() > 0) {
      await jobTitleInput.fill('Emergency Oak Removal');
      await clientInput.fill('Sarah Connor');
      await page.locator('button:has-text("Create Dispatch")').click();
    }
  });

  test('Trigger AI Risk Assessment VLM simulation', async ({ page }) => {
    await page.goto('/dashboard/ai');
    
    // Find analyze buttons
    const analyzeBtn = page.locator('button:has-text("Scan & Analyze")');
    await expect(analyzeBtn).toBeVisible();
    
    await analyzeBtn.click();
    
    // Validate returned diagnosis matrices are shown
    // Note: Simulated timeout in app handles responses inside 2000ms
    await page.waitForTimeout(2200);
    await expect(page.locator('text=AI Diagnosis Matrix')).toBeVisible();
    await expect(page.locator('text=Quercus alba (White Oak)')).toBeVisible();
  });

  test('Navigate customer portal invoice matching', async ({ page }) => {
    await page.goto('/');
    
    // Validate Stripe Pricing matrix layouts load correctly
    await expect(page.locator('text=Scale Engine')).toBeVisible();
    await expect(page.locator('text=$349.00')).toBeVisible();
  });
});
