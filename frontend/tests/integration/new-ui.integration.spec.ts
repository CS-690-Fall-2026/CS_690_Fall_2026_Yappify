import { fileURLToPath } from "node:url";
import { expect, test, type Page } from "../coverage-test";
import { makeWav } from "../rules/wav";

const recordingInput = fileURLToPath(new URL("../acceptance/fixtures/tone.wav", import.meta.url));

test.use({
  permissions: ["microphone"],
  launchOptions: {
    args: [
      "--use-fake-ui-for-media-stream",
      "--use-fake-device-for-media-stream",
      `--use-file-for-fake-audio-capture=${recordingInput}`,
      "--autoplay-policy=no-user-gesture-required",
    ],
  },
});

test.beforeEach(async ({ page, request }) => {
  expect((await request.post("/api/test/reset")).status()).toBe(204);
  await page.goto("/");
});

function wavFile(name: string, seconds: number) {
  return { name, mimeType: "audio/wav", buffer: makeWav(seconds) };
}

const OWNERSHIP_LABEL =
  "I confirm that I own this audio or have permission to upload it";

async function confirmOwnership(page: Page) {
  const box = page.getByLabel(OWNERSHIP_LABEL);
  if (!(await box.isChecked())) await box.check();
}

/** Opens the Upload screen through whichever navigation the viewport exposes. */
async function openUpload(page: Page) {
  const desktop = page.getByRole("navigation", { name: "Primary navigation" });
  if (await desktop.isVisible()) {
    await desktop.getByRole("button", { name: "Upload Clip" }).click();
    return;
  }
  await page
    .getByRole("navigation", { name: "Mobile navigation" })
    .getByRole("button", { name: "Upload", exact: true })
    .click();
}

/**
 * Pixel geometry of the ownership control: the checkbox box and every visual
 * line of its label text, measured from what the browser actually paints.
 * Class names and computed styles can look right while the pixels are wrong,
 * so the invariant is asserted on client rects only.
 */
async function ownershipGeometry(page: Page) {
  return page.locator(".upload-dropzone .field-checkbox").evaluate((field) => {
    const input = field.querySelector<HTMLInputElement>('input[type="checkbox"]');
    const text = field.querySelector<HTMLElement>(".field-checkbox-text");
    if (!input || !text) throw new Error("ownership checkbox markup is missing");
    const box = input.getBoundingClientRect();
    const range = document.createRange();
    range.selectNodeContents(text);
    const lines = Array.from(range.getClientRects()).map((r) => ({
      top: r.top,
      bottom: r.bottom,
      height: r.height,
    }));
    return { box: { top: box.top, bottom: box.bottom, height: box.height }, lines };
  });
}

async function registerViaUi(page: Page, username: string, displayName?: string) {
  await page.getByRole("button", { name: "Sign In" }).first().click();
  await page.getByRole("tab", { name: "Create Account" }).click();
  await page.getByLabel("Username *").fill(username);
  if (displayName) {
    await page.getByLabel("Display Name (optional)").fill(displayName);
  }
  await page.getByRole("button", { name: "Create Account" }).click();
  await expect(page.getByText(`Authenticated via X-User-Id:`)).toBeVisible();
}

test.describe("New Yappify UI end-to-end flows", () => {
  test("account creation, header auth persistence, login, and profile update", async ({ page }) => {
    await registerViaUi(page, "alice_creator", "Alice Creator");
    await expect(page.getByRole("status").filter({ hasText: /@alice_creator/i }).first()).toBeVisible();

    // Persists across reload via localStorage + X-User-Id lookup
    await page.reload();
    const userPill = page.getByRole("banner").getByRole("button", { name: "@alice_creator", exact: true });
    await expect(userPill).toBeVisible();

    // The account form starts from the signed-in account, not a static blank.
    await userPill.click();
    await expect(page.getByLabel("Username", { exact: true })).toHaveValue("alice_creator");
    await expect(page.getByLabel("Display Name", { exact: true })).toHaveValue("Alice Creator");

    // Update display name (sends X-User-Id header)
    await page.getByLabel("Display Name", { exact: true }).fill("Alice Updated");
    await page.getByRole("button", { name: "Save Changes" }).click();
    await expect(page.getByRole("status").filter({ hasText: "Profile updated." })).toBeVisible();
    await expect(page.getByLabel("Display Name", { exact: true })).toHaveValue("Alice Updated");

    // Sign out and log back in by username
    await page.getByRole("button", { name: "Sign Out" }).click();
    await page.getByLabel("Username or User ID").fill("alice_creator");
    await page.locator(".auth-panel").getByRole("button", { name: "Sign In", exact: true }).click();
    await expect(page.getByText("Authenticated via X-User-Id:")).toBeVisible();
    // Re-signed in: the form reflects the saved account, not the pre-save values.
    await expect(page.getByLabel("Display Name", { exact: true })).toHaveValue("Alice Updated");

    // Arm the destructive confirmation, then switch accounts. Neither the previous
    // account's values nor an armed delete may survive into the new session.
    await page.getByRole("button", { name: "Delete Account" }).click();
    await expect(page.getByText("This deletes your clips")).toBeVisible();

    await page.getByRole("button", { name: "Sign Out" }).click();
    await page.getByRole("tab", { name: "Create Account" }).click();
    await page.getByLabel("Username *").fill("bob_creator");
    await page.getByLabel("Display Name (optional)").fill("Bob Creator");
    await page.getByRole("button", { name: "Create Account" }).click();
    await expect(page.getByText("Authenticated via X-User-Id:")).toBeVisible();

    await expect(page.getByLabel("Username", { exact: true })).toHaveValue("bob_creator");
    await expect(page.getByLabel("Display Name", { exact: true })).toHaveValue("Bob Creator");
    // The delete confirmation belongs to the previous account and must be disarmed.
    await expect(page.getByRole("button", { name: "Delete Account" })).toBeVisible();
    await expect(page.getByText("This deletes your clips")).toHaveCount(0);
  });

  test("upload validation (60s limit & unsupported format) and My Clips pagination", async ({
    page,
  }) => {
    await registerViaUi(page, "uploader_one", "Uploader One");
    await page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Upload Clip" }).click();

    // The picker advertises the formats the validator accepts (decision 15).
    await expect(page.locator("#publish-audio-file")).toHaveAttribute(
      "accept",
      /\.mp3.*\.wav.*\.m4a/,
    );

    // Unsupported format (.ogg) rejected with error alert
    await confirmOwnership(page);
    await page.locator("#publish-audio-file").setInputFiles({
      name: "bad.ogg",
      mimeType: "audio/ogg",
      buffer: makeWav(2),
    });
    await expect(page.getByRole("alert").first()).toContainText("Unsupported audio format");

    // >60s clip rejected on frontend before submission
    await confirmOwnership(page);
    await page.locator("#publish-audio-file").setInputFiles(wavFile("too-long.wav", 61));
    await expect(page.locator("p.inline-error")).toContainText("60 seconds or shorter");

    // Upload 6 valid clips so pagination (page size 5) triggers
    for (let i = 1; i <= 6; i++) {
      await page.getByLabel("Title *").fill(`Clip Number ${i}`);
      await page.getByLabel("Description (supports #tags)").fill(`Sample clip ${i} #synth`);
      await page.getByLabel("Tags (optional, comma or space separated)").fill("chill, beats");
      if (i === 6) {
        await page.getByLabel("Transcript (optional)").fill("Hello world from clip six.");
      }
      await confirmOwnership(page);
    await page.locator("#publish-audio-file").setInputFiles(wavFile(`clip-${i}.wav`, 2));
      await expect(page.getByRole("button", { name: "Publish Clip" })).toBeEnabled();
      await page.getByRole("button", { name: "Publish Clip" }).click();
      await expect(page.getByRole("heading", { name: "My Uploaded Clips" })).toBeVisible();
      if (i < 6) {
        await page.getByRole("button", { name: "+ Upload Clip" }).click();
      }
    }

    // Page 1 shows 5 clips (newest first: 6..2), Page 2 shows Clip Number 1
    await expect(page.getByText("Page 1 of 2 (6 total)")).toBeVisible();
    await expect(page.getByRole("heading", { name: "Clip Number 6" })).toBeVisible();
    await expect(page.getByRole("heading", { name: "Clip Number 1" })).toHaveCount(0);

    await page.getByRole("button", { name: "Next" }).click();
    await expect(page.getByText("Page 2 of 2 (6 total)")).toBeVisible();
    await expect(page.getByRole("heading", { name: "Clip Number 1" })).toBeVisible();
  });

  test("feed browsing, likes, comments add/delete, follow/unfollow, profiles, search, and swipe player with canvas visualizer + transcript", async ({
    page,
  }) => {
    // 1. Register creator_a and publish 2 clips (1 with transcript, 1 without)
    await registerViaUi(page, "creator_a", "Creator Alpha");
    await page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Upload Clip" }).click();

    await page.getByLabel("Title *").fill("Morning Synth Jam");
    await page.getByLabel("Description (supports #tags)").fill("Warm analog pad #ambient");
    await page.getByLabel("Transcript (optional)").fill("This is the spoken transcript for Morning Synth Jam.");
    await confirmOwnership(page);
    await page.locator("#publish-audio-file").setInputFiles(wavFile("jam.wav", 3));
    await expect(page.getByRole("button", { name: "Publish Clip" })).toBeEnabled();
    await page.getByRole("button", { name: "Publish Clip" }).click();
    await expect(page.getByRole("heading", { name: "My Uploaded Clips" })).toBeVisible();

    await page.getByRole("button", { name: "+ Upload Clip" }).click();
    await page.getByLabel("Title *").fill("Midnight Drum Loop");
    await page.getByLabel("Description (supports #tags)").fill("Crisp beat #drums");
    await confirmOwnership(page);
    await page.locator("#publish-audio-file").setInputFiles(wavFile("drums.wav", 2));
    await expect(page.getByRole("button", { name: "Publish Clip" })).toBeEnabled();
    await page.getByRole("button", { name: "Publish Clip" }).click();
    await expect(page.getByRole("heading", { name: "My Uploaded Clips" })).toBeVisible();

    // 2. Sign out and register listener_b
    await page.getByRole("banner").getByRole("button", { name: "@creator_a", exact: true }).click();
    await page.getByRole("button", { name: "Sign Out" }).click();
    await page.getByRole("tab", { name: "Create Account" }).click();
    await page.getByLabel("Username *").fill("listener_b");
    await page.getByLabel("Display Name (optional)").fill("Listener Beta");
    await page.getByRole("button", { name: "Create Account" }).click();
    await expect(page.getByText("Authenticated via X-User-Id:")).toBeVisible();

    // 3. Browse Feed (From Other Users), like, view likes, comment & delete comment, toggle transcript
    await page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Feed", exact: true }).click();
    await expect(page.getByRole("heading", { name: "Morning Synth Jam" })).toBeVisible();
    await expect(page.getByRole("heading", { name: "Midnight Drum Loop" })).toBeVisible();

    const synthCard = page.locator("article.clip-card", { hasText: "Morning Synth Jam" });
    await synthCard.getByRole("button", { name: /^Like / }).click();
    await expect(synthCard.getByRole("button", { name: /^Liked / })).toHaveAccessibleName(/1 like/);
    await expect(synthCard.getByTestId("like-count")).toHaveText("1");
    await synthCard.getByRole("button", { name: "View likes" }).click();
    await expect(synthCard.locator(".likers-panel")).toContainText("@listener_b");

    // Unlike is idempotent: the open panel drops the viewer, and a second like restores one row.
    await synthCard.getByRole("button", { name: /^Liked / }).click();
    await expect(synthCard.getByRole("button", { name: /^Like / })).toHaveAccessibleName(/0 likes/);
    await expect(synthCard.getByTestId("like-count")).toHaveText("0");
    await expect(synthCard.locator(".likers-panel")).not.toContainText("@listener_b");
    await synthCard.getByRole("button", { name: /^Like / }).click();
    await expect(synthCard.getByRole("button", { name: /^Liked / })).toHaveAccessibleName(/1 like/);
    await expect(synthCard.getByTestId("like-count")).toHaveText("1");

    // The server owns the like: a reload renders the same state from the feed payload.
    await page.reload();
    const reloadedSynth = page.locator("article.clip-card", { hasText: "Morning Synth Jam" });
    await expect(reloadedSynth.getByRole("button", { name: /^Liked / })).toHaveAccessibleName(
      /1 like/,
    );
    await expect(reloadedSynth.getByTestId("like-count")).toHaveText("1");

    // Collapsible transcript
    await expect(synthCard.getByText("This is the spoken transcript for Morning Synth Jam.")).toHaveCount(0);
    await synthCard.getByRole("button", { name: /Transcript/i }).click();
    await expect(synthCard.getByText("This is the spoken transcript for Morning Synth Jam.")).toBeVisible();
    await synthCard.getByRole("button", { name: /Transcript/i }).click();
    await expect(synthCard.getByText("This is the spoken transcript for Morning Synth Jam.")).toHaveCount(0);

    // Add & delete own comment
    await synthCard.getByRole("button", { name: /Comments/i }).click();
    await synthCard.getByLabel("Add a comment").fill("Awesome groove!");
    await synthCard.getByRole("button", { name: "Post" }).click();
    await expect(synthCard.getByText("Awesome groove!")).toBeVisible();
    await synthCard.getByRole("button", { name: "Delete comment" }).click();
    await expect(synthCard.getByText("Awesome groove!")).toHaveCount(0);

    // Follow creator_a and check profile (clips, followers, following)
    await synthCard.getByRole("button", { name: /^Follow$/ }).click();
    await expect(synthCard.getByRole("button", { name: /Following/i })).toBeVisible();

    await synthCard.locator(".author-pill").click();
    await expect(page.getByRole("heading", { name: "Creator Alpha" })).toBeVisible();
    await expect(page.locator(".follow-status-pill")).toHaveText("Following ✓");
    await page.getByRole("tab", { name: /Followers \(1\)/i }).click();
    await expect(page.locator(".follow-list")).toContainText("@listener_b");

    // Unfollow from profile
    await page.getByRole("button", { name: "Unfollow" }).click();
    await expect(page.getByText("Not following")).toBeVisible();

    // 4. Search by username, title, and tag
    await page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Search" }).click();
    await page.getByLabel("Search users and clips").fill("#ambient");
    await expect(page.getByRole("heading", { name: "Morning Synth Jam" })).toBeVisible();
    await expect(page.getByRole("heading", { name: "Midnight Drum Loop" })).toHaveCount(0);

    await page.getByLabel("Search users and clips").fill("creator_a");
    await expect(page.getByRole("heading", { name: "Users (1)" })).toBeVisible();

    // 5. Feed swipe mode with Canvas Visualizer, Play/Pause, Skip, and Collapsible Transcript
    await page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Feed", exact: true }).click();
    await page.getByRole("tab", { name: "Swipe" }).click();
    await expect(page.getByRole("region", { name: "Swipe feed" })).toBeVisible();
    const canvas = page.locator("canvas.visualizer-canvas");
    await expect(canvas).toBeVisible();
    const box = await canvas.boundingBox();
    expect(box?.width).toBeGreaterThan(100);
    expect(box?.height).toBeGreaterThan(50);

    // First clip in swipe feed is newest ("Midnight Drum Loop", no transcript)
    await expect(page.getByRole("heading", { name: "Midnight Drum Loop" })).toBeVisible();
    await page.getByRole("button", { name: /Play/i }).click();
    await expect(page.getByRole("button", { name: /Pause/i })).toBeVisible();
    await page.getByRole("button", { name: /Pause/i }).click();
    await expect(page.getByRole("button", { name: /Play/i })).toBeVisible();

    // Skip to next clip ("Morning Synth Jam", has transcript)
    await page.getByRole("button", { name: /Skip/i }).click();
    await expect(page.getByRole("heading", { name: "Morning Synth Jam" })).toBeVisible();
    await page.getByRole("button", { name: /Transcript/i }).click();
    await expect(page.getByText("This is the spoken transcript for Morning Synth Jam.")).toBeVisible();

    // Swipe right (pointer drag across visualizer canvas) back to "Midnight Drum Loop"
    const canvasBox = await canvas.boundingBox();
    if (canvasBox) {
      const startX = canvasBox.x + 60;
      const startY = canvasBox.y + canvasBox.height / 2;
      await page.mouse.move(startX, startY);
      await page.mouse.down();
      await page.mouse.move(startX + 140, startY, { steps: 6 });
      await page.mouse.up();
    }
    await expect(page.getByRole("heading", { name: "Midnight Drum Loop" })).toBeVisible();
  });

  test("swipe player keeps the like state through unlike, next, and previous", async ({
    page,
    request,
  }) => {
    const owner = await (
      await request.post("/api/users", { data: { username: "swipe_owner" } })
    ).json();
    for (const title of ["Swipe Deck One", "Swipe Deck Two"]) {
      const published = await request.post("/api/clips", {
        headers: { "X-User-Id": String(owner.id) },
        multipart: {
          title,
          file: { name: `${title}.wav`, mimeType: "audio/wav", buffer: makeWav(2) },
        },
      });
      expect(published.status()).toBe(201);
    }

    await registerViaUi(page, "swipe_listener", "Swipe Listener");
    await page
      .getByRole("navigation", { name: "Primary navigation" })
      .getByRole("button", { name: "Feed", exact: true })
      .click();
    await page.getByRole("tab", { name: "Swipe" }).click();

    const player = page.getByRole("region", { name: /^Swipeable player:/ });
    await expect(player).toBeVisible();
    // The symbol is decorative; the state is the label word plus aria-pressed.
    const likeButton = player.getByRole("button", { name: /Like \(\d+\)$/ });
    const countOf = async (button: typeof likeButton) => {
      const text = (await button.innerText()).match(/\((\d+)\)$/);
      expect(text, `no like count in "${await button.innerText()}"`).toBeTruthy();
      return Number(text![1]);
    };

    await expect(likeButton).toHaveAttribute("aria-pressed", "false");
    const initialCount = await countOf(likeButton);

    // A like must survive leaving the clip and coming back: the deck renders the clip entry,
    // so a stale fetched payload cannot resurrect an older state.
    await likeButton.click();
    const likedButton = player.getByRole("button", { name: /Liked \(\d+\)$/ });
    await expect(likedButton).toHaveAttribute("aria-pressed", "true");
    await expect(likedButton).toContainText(`(${initialCount + 1})`);

    await player.getByRole("button", { name: /Skip/ }).click();
    await expect(page.getByRole("heading", { name: "Swipe Deck One" })).toBeVisible();
    await player.getByRole("button", { name: /Previous/ }).click();
    await expect(page.getByRole("heading", { name: "Swipe Deck Two" })).toBeVisible();
    const returnedLiked = player.getByRole("button", { name: /Liked \(\d+\)$/ });
    await expect(returnedLiked).toHaveAttribute("aria-pressed", "true");
    await expect(returnedLiked).toContainText(`(${initialCount + 1})`);

    // And a removed like must stay removed across the same trip.
    await returnedLiked.click();
    const unlikedButton = player.getByRole("button", { name: /Like \(\d+\)$/ });
    await expect(unlikedButton).toHaveAttribute("aria-pressed", "false");
    await expect(unlikedButton).toContainText(`(${initialCount})`);

    await player.getByRole("button", { name: /Skip/ }).click();
    await expect(page.getByRole("heading", { name: "Swipe Deck One" })).toBeVisible();
    await player.getByRole("button", { name: /Previous/ }).click();
    await expect(page.getByRole("heading", { name: "Swipe Deck Two" })).toBeVisible();

    const backButton = player.getByRole("button", { name: /Like \(\d+\)$/ });
    await expect(backButton).toHaveAttribute("aria-pressed", "false");
    await expect(backButton).toContainText(`(${initialCount})`);
  });

  test("like faults leave the control unchanged and the like retries exactly once", async ({
    page,
    request,
  }) => {
    const owner = await (
      await request.post("/api/users", { data: { username: "fault_owner" } })
    ).json();
    for (const title of ["Fault Put Clip", "Fault Delete Clip", "Fault Retry Clip"]) {
      const published = await request.post("/api/clips", {
        headers: { "X-User-Id": String(owner.id) },
        multipart: {
          title,
          file: { name: `${title}.wav`, mimeType: "audio/wav", buffer: makeWav(2) },
        },
      });
      expect(published.status()).toBe(201);
    }

    await registerViaUi(page, "fault_listener", "Fault Listener");
    await page
      .getByRole("navigation", { name: "Primary navigation" })
      .getByRole("button", { name: "Feed", exact: true })
      .click();

    const card = (title: string) => page.locator("article.clip-card", { hasText: title });

    // 1. PUT fails with STORAGE_FAILED: a definitive rejection is not retried, the button stays in
    // its pre-click state, and an error shows.
    let rejectedAttempts = 0;
    await page.route("**/api/clips/*/likes", async (route) => {
      if (route.request().method() === "PUT") {
        rejectedAttempts += 1;
        await route.fulfill({
          status: 500,
          contentType: "application/json",
          body: JSON.stringify({
            error: { code: "STORAGE_FAILED", message: "Storage failed.", details: null },
          }),
        });
        return;
      }
      await route.continue();
    });

    const putCard = card("Fault Put Clip");
    const putLike = putCard.getByRole("button", { name: /^Like / });
    await expect(putLike).toHaveAccessibleName(/0 likes/);
    await putLike.click();
    await expect(page.getByRole("alert").last()).toBeVisible();
    await expect(putCard.getByRole("button", { name: /^Like / })).toHaveAccessibleName(/0 likes/);
    await expect(putCard.getByTestId("like-count")).toHaveText("0");
    expect(rejectedAttempts, "a 5xx is a definitive rejection, not an unknown outcome").toBe(1);
    await page.unroute("**/api/clips/*/likes");

    // 2. DELETE fails with CLIP_NOT_FOUND after a successful like: the like stays Liked.
    const deleteCard = card("Fault Delete Clip");
    await deleteCard.getByRole("button", { name: /^Like / }).click();
    await expect(deleteCard.getByRole("button", { name: /^Liked / })).toHaveAccessibleName(
      /1 like/,
    );

    await page.route("**/api/clips/*/likes", async (route) => {
      if (route.request().method() === "DELETE") {
        await route.fulfill({
          status: 404,
          contentType: "application/json",
          body: JSON.stringify({
            error: { code: "CLIP_NOT_FOUND", message: "Clip not found.", details: null },
          }),
        });
        return;
      }
      await route.continue();
    });

    const beforeAlerts = await page.getByRole("alert").count();
    await deleteCard.getByRole("button", { name: /^Liked / }).click();
    await expect
      .poll(async () => page.getByRole("alert").count())
      .toBeGreaterThan(beforeAlerts);
    await expect(deleteCard.getByRole("button", { name: /^Liked / })).toHaveAccessibleName(
      /1 like/,
    );
    await expect(deleteCard.getByTestId("like-count")).toHaveText("1");
    await page.unroute("**/api/clips/*/likes");

    // 3. The first PUT is lost to the network, the client retries once, and the like lands once.
    let putAttempts = 0;
    await page.route("**/api/clips/*/likes", async (route) => {
      if (route.request().method() !== "PUT") {
        await route.continue();
        return;
      }
      putAttempts += 1;
      if (putAttempts === 1) {
        await route.abort("failed");
        return;
      }
      await route.continue();
    });

    const retryCard = card("Fault Retry Clip");
    await retryCard.getByRole("button", { name: /^Like / }).click();
    await expect(retryCard.getByRole("button", { name: /^Liked / })).toHaveAccessibleName(
      /1 like/,
    );
    await expect(retryCard.getByTestId("like-count")).toHaveText("1");
    expect(putAttempts, "the client retries a lost PUT exactly once").toBe(2);
    await page.unroute("**/api/clips/*/likes");
  });

  // Invariant A: the box sits on the same row as the first line of its label.
  test("ownership checkbox is inline with the first line of its label at 1280x900 and 375x812", async ({
    page,
  }) => {
    for (const viewport of [
      { width: 1280, height: 900 },
      { width: 375, height: 812 },
    ]) {
      await page.setViewportSize(viewport);
      await page.goto("/");
      await openUpload(page);

      const geometry = await ownershipGeometry(page);
      const first = geometry.lines[0];
      expect(first, `no label line measured at ${viewport.width}px`).toBeTruthy();
      const boxCenter = geometry.box.top + geometry.box.height / 2;
      const lineCenter = first.top + first.height / 2;
      const where = `at ${viewport.width}x${viewport.height}: ${JSON.stringify(geometry)}`;

      // The control and its text must both paint, otherwise this proves nothing.
      expect(geometry.box.height, `checkbox not rendered ${where}`).toBeGreaterThan(4);
      expect(first.height, `label text did not paint ${where}`).toBeGreaterThan(0);

      // Same row: the box's vertical center matches the first line's center.
      expect(Math.abs(boxCenter - lineCenter), `checkbox off its label's first line ${where}`)
        .toBeLessThanOrEqual(3);

      // Not stacked above: a whole-line gap (the old column layout) fails here.
      expect(boxCenter, `checkbox sits above the first line of its label ${where}`)
        .toBeGreaterThanOrEqual(first.top);
      expect(geometry.box.top, `checkbox sits below the first line of its label ${where}`)
        .toBeLessThanOrEqual(lineCenter);

      // When the label wraps, the box stays on the first line, not between lines.
      if (geometry.lines.length > 1) {
        expect(boxCenter, `checkbox drifted onto a later label line ${where}`)
          .toBeLessThan(geometry.lines[1].top);
      }
    }
  });

  // Invariant B: an unchecked confirmation must block the picker and publishing.
  test("ownership confirmation gates choosing a file and publishing", async ({ page }) => {
    await page.setViewportSize({ width: 1280, height: 900 });
    await registerViaUi(page, "gate_checker", "Gate Checker");
    await openUpload(page);

    const confirm = page.getByRole("checkbox", { name: OWNERSHIP_LABEL, exact: true });
    const fileInput = page.locator("#publish-audio-file");
    const publish = page.getByRole("button", { name: /Publish Clip|Uploading clip/ });
    const hint = page.getByText("Confirm ownership above to choose a file.");

    // Record mode is the user's own audio: no confirmation control at all.
    await page.getByRole("tab", { name: "Record Audio" }).click();
    await expect(page.getByRole("checkbox", { name: OWNERSHIP_LABEL, exact: true })).toHaveCount(0);
    await expect(page.locator("#publish-audio-file")).toHaveCount(0);
    await expect(page.getByRole("button", { name: "Start Recording" })).toBeEnabled();
    await expect(publish).toBeDisabled(); // nothing captured yet
    await page.getByRole("tab", { name: "Select File" }).click();

    // Unchecked by default: the picker is locked, publishing is locked, the hint shows.
    await expect(confirm).not.toBeChecked();
    await expect(fileInput).toBeDisabled();
    await expect(publish).toBeDisabled();
    await expect(hint).toBeVisible();

    // Checking unlocks the picker only; publishing still needs a validated file.
    await confirm.check();
    await expect(fileInput).toBeEnabled();
    await expect(hint).toHaveCount(0);
    await expect(publish).toBeDisabled();

    // A valid WAV plus confirmation unlocks publishing.
    await fileInput.setInputFiles(wavFile("tone.wav", 2));
    await expect(page.getByText("tone.wav")).toBeVisible();
    await expect(publish).toBeEnabled();

    // Unchecking AFTER selecting must re-gate both the picker and publishing.
    await confirm.uncheck();
    await expect(publish).toBeDisabled();
    await expect(fileInput).toBeDisabled();
    await expect(hint).toBeVisible();

    // Re-checking restores the already-validated file's path to publishing.
    await confirm.check();
    await expect(publish).toBeEnabled();
  });

  test("mobile viewport renders responsive navigation without horizontal overflow", async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 812 });
    await page.goto("/");

    const mobileNav = page.getByRole("navigation", { name: "Mobile navigation" });
    await expect(mobileNav).toBeVisible();

    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth > document.documentElement.clientWidth,
    );
    expect(overflow).toBe(false);
  });

  test("Feed is the landing view and allows recording with metadata", async ({ page }) => {
    await expect(page.getByRole("heading", { name: "Feed", exact: true })).toBeVisible();
    await expect(page.getByRole("tab", { name: "List" })).toHaveAttribute("aria-selected", "true");
    await expect(page.getByRole("tab", { name: "All Clips" })).toHaveCount(0);

    await registerViaUi(page, "rec_publisher", "Recorder User");

    // Record directly inside Upload Clip tab and publish with title/description/tags/transcript
    await page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Upload Clip" }).click();
    await page.getByRole("tab", { name: "Record Audio" }).click();
    // Recordings are the user's own audio, so the ownership gate must not appear.
    await expect(page.getByRole("checkbox", { name: OWNERSHIP_LABEL, exact: true })).toHaveCount(0);
    await page.getByRole("button", { name: "Start Recording" }).click();
    await page.waitForTimeout(1_200);
    await page.getByRole("button", { name: "Stop Recording" }).click();

    await expect(page.getByText("recording.wav")).toBeVisible({ timeout: 10_000 });
    await page.getByLabel("Title *").fill("Live Mic Take");
    await page.getByLabel("Description (supports #tags)").fill("Recorded straight in the browser");
    await page.getByLabel("Tags (optional, comma or space separated)").fill("voice, live");
    await page.getByLabel("Transcript (optional)").fill("Testing one two three.");
    await page.getByRole("button", { name: "Publish Clip" }).click();

    await expect(page.getByRole("heading", { name: "My Uploaded Clips" })).toBeVisible();
    await expect(page.getByRole("heading", { name: "Live Mic Take" })).toBeVisible();

    // Return to the feed: the new clip shows there, and the removed dashboard cards stay gone
    await page.getByRole("navigation", { name: "Primary navigation" }).getByRole("button", { name: "Feed", exact: true }).click();
    await expect(page.getByRole("heading", { name: "Live Mic Take" })).toBeVisible();
    await expect(page.getByRole("heading", { name: "Creators", exact: true })).toHaveCount(0);
    await expect(page.getByRole("heading", { name: "Trending Tags", exact: true })).toHaveCount(0);
  });
});
