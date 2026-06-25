import { expect, test } from "@playwright/test";

// Selectors use data-test attributes, never localized text (the queue is multilingual).
test("dispatcher: login → queue → understanding → dispatch → confirm", async ({ page }) => {
  await page.goto("/login");
  await page.fill('[name=email]', "demo@fieldmind.local");
  await page.fill('[name=password]', "demo");
  await page.click('button[type=submit]');
  await expect(page).toHaveURL(/queue/);

  // open the first understood (clickable) row
  await page.locator('[data-test="queue-row"]').first().click();
  await expect(page).toHaveURL(/queue\//);

  // confirm & dispatch
  await page.getByText(/Confirm & dispatch/i).click();
  await expect(page).toHaveURL(/dispatch\//);

  // lock the top recommendation
  await page.locator('[data-test="confirm-top"]').click();
  await expect(page).toHaveURL(/schedule/, { timeout: 5000 });
});

test("dispatcher: emergency yields reschedule option(s)", async ({ page }) => {
  await page.goto("/login");
  await page.fill('[name=email]', "demo@fieldmind.local");
  await page.fill('[name=password]', "demo");
  await page.click('button[type=submit]');
  await page.goto("/schedule");
  await page.getByRole("button", { name: /Inject P1 emergency/i }).click();
  await expect(page.getByText(/trade-off option/i)).toBeVisible({ timeout: 10000 });
});

test("dispatcher: metrics shows truck-roll savings", async ({ page }) => {
  await page.goto("/login");
  await page.fill('[name=email]', "demo@fieldmind.local");
  await page.fill('[name=password]', "demo");
  await page.click('button[type=submit]');
  await page.goto("/metrics");
  await expect(page.getByText(/Truck-roll cost saved/i)).toBeVisible();
});
