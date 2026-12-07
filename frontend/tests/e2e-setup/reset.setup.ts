import { expect, test as setup } from "@playwright/test";

/**
 * Resets the isolated test backend before a locked acceptance spec runs
 * (docs/backend-design.md §9; Final Milestone 5b plan D1).
 *
 * The locked specs cannot reset state themselves, and once the UI loads
 * persisted clips on mount, a recording saved by AC-1 would otherwise appear
 * first on AC-7's page.
 *
 * Outstanding requests: AC-1 ends right after Stop, while its background
 * recording save may still be running. If the request body reached the server
 * before the page closed, the server can commit it after a reset. So this
 * resets and then requires both slots to stay empty for a continuous quiet
 * window. Any late write restarts the window with a new reset. If the backend
 * does not become quiet within the deadline, the setup fails instead of
 * letting state leak into the next spec.
 */
const QUIET_WINDOW_MS = 2_000;
const POLL_MS = 250;
const DEADLINE_MS = 30_000;

setup("reset test backend state", async ({ request }) => {
  const reset = async () => expect((await request.post("/api/test/reset")).status()).toBe(204);
  const slotsEmpty = async () =>
    (await request.get("/api/uploads/current")).status() === 404 &&
    (await request.get("/api/recordings/current")).status() === 404;

  const deadline = Date.now() + DEADLINE_MS;
  await reset();
  let quietSince = Date.now();
  while (Date.now() - quietSince < QUIET_WINDOW_MS) {
    expect(Date.now(), "backend did not become quiet after reset").toBeLessThan(deadline);
    await new Promise((resolve) => setTimeout(resolve, POLL_MS));
    if (!(await slotsEmpty())) {
      await reset();
      quietSince = Date.now();
    }
  }
  expect(await slotsEmpty()).toBe(true);
});
