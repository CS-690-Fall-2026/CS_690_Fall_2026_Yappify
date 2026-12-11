import { expect, test } from "../coverage-test";
import { makeWav } from "../rules/wav";

/**
 * Ephemeral likes: a logged-out visitor's like lives only in the browser, keeps the
 * server's like shape with the reserved ephemeral user id, survives a reload, never
 * reaches the backend, and moves to the account on sign-in before being purged.
 */
const STORAGE_KEY = "yappify_ephemeral_likes_v1";
const EPHEMERAL_USER_ID = "00000000-0000-0000-0000-000000000000";

test.beforeEach(async ({ request }) => {
  expect((await request.post("/api/test/reset")).status()).toBe(204);
});

test("a logged-out like stays local, survives reload, and converts on sign-in", async ({
  page,
  request,
}) => {
  const owner = await (await request.post("/api/users", { data: { username: "ephemeral_owner" } })).json();
  const listener = await (
    await request.post("/api/users", { data: { username: "ephemeral_listener" } })
  ).json();

  const published = await request.post("/api/clips", {
    headers: { "X-User-Id": String(owner.id) },
    multipart: {
      title: "Ephemeral Target",
      file: { name: "tone.wav", mimeType: "audio/wav", buffer: makeWav(2) },
    },
  });
  expect(published.status()).toBe(201);
  const clip = await published.json();

  await page.goto("/");
  const card = page.locator("article.clip-card", { hasText: "Ephemeral Target" });
  await expect(card).toBeVisible();

  const likeButton = card.getByRole("button", { name: /^Like / });
  await expect(likeButton).toHaveAttribute("aria-pressed", "false");
  await likeButton.click();
  await expect(card.getByRole("button", { name: /^Liked / })).toHaveAttribute(
    "aria-pressed",
    "true",
  );
  await expect(card.getByTestId("like-count")).toHaveText("1");

  // Stored with the reserved ephemeral id and the same shape the server returns.
  const stored = await page.evaluate((key) => {
    const raw = localStorage.getItem(key);
    return raw ? (JSON.parse(raw) as Array<Record<string, unknown>>) : [];
  }, STORAGE_KEY);
  expect(stored).toHaveLength(1);
  expect(stored[0]).toMatchObject({
    clipId: clip.id,
    userId: EPHEMERAL_USER_ID,
  });
  expect(typeof stored[0].id).toBe("number");
  expect(typeof stored[0].createdAt).toBe("string");

  // The backend never saw it: no like exists for the clip yet.
  const before = await (await request.get(`/api/clips/${clip.id}/likes`)).json();
  expect(before.total).toBe(0);

  // Survives a reload (client-only persistence).
  await page.reload();
  const reloadedCard = page.locator("article.clip-card", { hasText: "Ephemeral Target" });
  await expect(reloadedCard.getByTestId("like-count")).toHaveText("1");
  await expect(reloadedCard.getByRole("button", { name: /^Liked / })).toHaveAttribute(
    "aria-pressed",
    "true",
  );

  // Sign in as the listener; the stored like is imported for that account, then purged.
  await page.getByRole("button", { name: "Sign In" }).first().click();
  await page.getByLabel("Username or User ID").fill("ephemeral_listener");
  await page.locator("form").getByRole("button", { name: "Sign In", exact: true }).click();
  await expect(page.getByText("Authenticated via X-User-Id:")).toBeVisible();

  await expect
    .poll(async () => (await (await request.get(`/api/clips/${clip.id}/likes`)).json()).total)
    .toBe(1);

  const storedLikes = await (await request.get(`/api/clips/${clip.id}/likes`)).json();
  expect(storedLikes.items[0].userId).toBe(listener.id);

  const purged = await page.evaluate((key) => localStorage.getItem(key), STORAGE_KEY);
  expect(purged).toBeNull();

  // The feed shows the like from the account, counted once (no ephemeral overlay left).
  await page
    .getByRole("navigation", { name: "Primary navigation" })
    .getByRole("button", { name: "Feed", exact: true })
    .click();
  const signedInCard = page.locator("article.clip-card", { hasText: "Ephemeral Target" });
  await expect(signedInCard.getByTestId("like-count")).toHaveText("1");
  await expect(signedInCard.getByRole("button", { name: /^Liked / })).toHaveAttribute(
    "aria-pressed",
    "true",
  );
});
