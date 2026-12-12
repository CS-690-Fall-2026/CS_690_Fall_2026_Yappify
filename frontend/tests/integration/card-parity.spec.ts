import { fileURLToPath } from "node:url";
import { test, expect, type Locator } from "@playwright/test";

/**
 * Design-surface parity between the two card renderings.
 *
 * `design/preview/feed.html` exists so the design pane can show a feed without a backend. That makes
 * it a second description of how a card looks. This test holds the two together on the surface
 * that is actually duplicated — the ordered list of `data-slot` elements and their rendered text —
 * and deliberately ignores everything else (styling, behaviour, the follow button, comments thread,
 * liker panel), which the fixture does not attempt to reproduce.
 *
 * It runs with the normal suite, so running the commit gate (`npm test`) is what enforces it;
 * design iteration is unconstrained until that point.
 */

const PREVIEW_PATH = fileURLToPath(
  new URL("../../../design/preview/feed.html", import.meta.url),
);

type Slot = { slot: string; text: string };

async function slotsOf(scope: Locator): Promise<Slot[]> {
  return scope.locator("[data-slot]").evaluateAll((nodes) =>
    nodes.map((node) => ({
      slot: (node as HTMLElement).dataset.slot ?? "",
      text: (node.textContent ?? "").replace(/\s+/g, " ").trim(),
    })),
  );
}

test("the fixture card and the app card render the same design surface", async ({ page, request }) => {
  const listing = await (await request.get("/api/clips?page=1&pageSize=1")).json();
  const clip = listing.items[0];
  expect(clip, "the seeded demo clip must be present").toBeTruthy();

  const [author, likes, comments, transcription] = await Promise.all([
    (await request.get(`/api/users/${clip.ownerId}`)).json(),
    (await request.get(`/api/clips/${clip.id}/likes?page=1&pageSize=100`)).json(),
    (await request.get(`/api/clips/${clip.id}/comments?page=1&pageSize=5`)).json(),
    (await request.get(`/api/clips/${clip.id}/transcription`)).json(),
  ]);

  // The app, rendered by the real components against the isolated test backend.
  await page.goto("/");
  const card = page.locator("article.clip-card").first();
  await expect(card).toBeVisible();
  const appSlots = await slotsOf(card);

  // The fixture, rendered from the same payloads. Data is injected rather than read from
  // `.od-preview/data/`, which is local: the file under test is the page, not the snapshot.
  const fixturePage = await page.context().newPage();
  await fixturePage.addInitScript((payload: Record<string, unknown>) => {
    const known = payload as Record<string, unknown>;
    window.fetch = (async (input: RequestInfo | URL) => {
      const key = typeof input === "string" ? input : String((input as Request).url);
      if (!(key in known)) return new Response("", { status: 404 });
      return new Response(JSON.stringify(known[key]), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      });
    }) as typeof window.fetch;
  }, {
    "./data/clips.json": { ...listing, items: [clip] },
    [`./data/users/${clip.ownerId}.json`]: author,
    [`./data/clips/${clip.id}/likes.json`]: likes,
    [`./data/clips/${clip.id}/comments.json`]: comments,
    [`./data/clips/${clip.id}/transcription.json`]: transcription,
  });

  await fixturePage.goto(`file://${PREVIEW_PATH}`);
  await expect(fixturePage.locator("article.card").first()).toBeVisible();
  const fixtureSlots = await slotsOf(fixturePage.locator("main"));
  await fixturePage.close();

  expect(appSlots.length, "the design surface should be worth comparing").toBeGreaterThanOrEqual(10);

  // Exact comparison: same slots, same order, same rendered text. Values come from the same
  // payloads, so a difference means one side renders the design differently.
  expect(fixtureSlots).toEqual(appSlots);
});
