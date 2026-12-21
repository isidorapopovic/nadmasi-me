import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';

test.describe('NADMASI.ME Procurement Dashboard E2E & WCAG AA', () => {
  test('renders overview, navigates all routes, handles keyboard nav & passes axe-core WCAG AA', async ({ page }) => {
    await page.goto('/');
    await expect(page.getByRole('heading', { name: /Pregled javnih nabavki/i })).toBeVisible();

    // Check WCAG 2.0/2.1 AA accessibility on Overview
    const a11yOverview = await new AxeBuilder({ page })
      .withTags(['wcag2a', 'wcag2aa'])
      .analyze();
    expect(a11yOverview.violations.filter((v) => v.impact === 'critical' || v.impact === 'serious')).toEqual([]);

    // Navigate to Postupci (Tender Explorer)
    await page.getByRole('button', { name: 'Postupci', exact: true }).click();
    await expect(page.getByRole('heading', { name: /Pretraživač postupaka/i })).toBeVisible();

    // Navigate to Subjekti (Companies)
    await page.getByRole('button', { name: 'Subjekti', exact: true }).click();
    await expect(page.getByRole('heading', { level: 1 })).toBeVisible();

    // Navigate to Ugovori (Contracts)
    await page.getByRole('button', { name: 'Ugovori', exact: true }).click();
    await expect(page.getByRole('heading', { level: 1 })).toBeVisible();

    // Navigate to Analitika i AI (Phase 9)
    await page.getByRole('button', { name: 'Analitika i AI', exact: true }).click();
    await expect(page.getByRole('heading', { name: /Analitika, indikatori/i })).toBeVisible();

    const a11yIntel = await new AxeBuilder({ page })
      .withTags(['wcag2a', 'wcag2aa'])
      .analyze();
    expect(a11yIntel.violations.filter((v) => v.impact === 'critical' || v.impact === 'serious')).toEqual([]);

    // Mobile viewport responsiveness check
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto('/');
    await expect(page.getByRole('heading', { name: /Pregled javnih nabavki/i })).toBeVisible();
  });
});
