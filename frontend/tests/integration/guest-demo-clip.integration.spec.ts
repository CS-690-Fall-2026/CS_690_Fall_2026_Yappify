import { expect, test } from "../coverage-test";

/**
 * Guest demo clip: a logged-out visitor gets a bundled, playable sample on the feed,
 * and it disappears once an account is active.
 */
test.beforeEach(async ({ request }) => {
  expect((await request.post("/api/test/reset")).status()).toBe(204);
});

test("guest sees and can play the demo clip; it disappears after signing in", async ({ page }) => {
  await page.goto("/");

  const card = page.getByTestId("guest-demo-clip");
  await expect(card).toBeVisible();
  await expect(card.getByRole("heading", { name: "oof" })).toBeVisible();
  await expect(card.getByText("Demo clip — no account needed.")).toBeVisible();

  const audio = card.locator("audio");
  await expect(audio).toHaveAttribute("src", /^data:audio\/wav;base64,/);
  await expect
    .poll(() => audio.evaluate((el: HTMLAudioElement) => el.duration))
    .toBeGreaterThan(0.2);

  const play = card.getByRole("button", { name: /play demo/i });
  await expect(play).toBeEnabled();
  await play.click();
  await expect.poll(() => audio.evaluate((el: HTMLAudioElement) => el.paused)).toBe(false);
  await expect(card.getByRole("button", { name: /pause demo/i })).toBeVisible();

  // Signing in replaces the guest view, so the demo card goes away.
  await page.getByRole("button", { name: "Sign In" }).first().click();
  await page.getByRole("tab", { name: "Create Account" }).click();
  await page.getByLabel("Username *").fill("demo_viewer");
  await page.getByRole("button", { name: "Create Account" }).click();
  await expect(page.getByText("Authenticated via X-User-Id:")).toBeVisible();

  await page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Feed", exact: true }).click();
  await expect(page.getByTestId("guest-demo-clip")).toHaveCount(0);
});
