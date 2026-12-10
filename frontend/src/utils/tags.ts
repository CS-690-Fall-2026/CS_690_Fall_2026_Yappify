/** Extract unique lowercase #tags from a clip description. */
export function extractTags(text: string | null | undefined): string[] {
  if (!text) return [];
  const matches = text.match(/#([a-zA-Z0-9_-]{1,32})/g) ?? [];
  const seen = new Set<string>();
  const tags: string[] = [];
  for (const raw of matches) {
    const clean = raw.slice(1).toLowerCase();
    if (clean && !seen.has(clean)) {
      seen.add(clean);
      tags.push(clean);
    }
  }
  return tags;
}

/** Merge an optional comma/space-separated tags string into description as #hashtags. */
export function mergeDescriptionAndTags(description: string, tagsInput: string): string | undefined {
  const base = description.trim();
  const rawTokens = tagsInput
    .split(/[\s,]+/)
    .map((token) => token.trim().replace(/^#+/, ""))
    .filter((token) => /^[a-zA-Z0-9_-]{1,32}$/.test(token));

  const existing = new Set(extractTags(base));
  const extraTags = Array.from(new Set(rawTokens.map((t) => t.toLowerCase()))).filter(
    (tag) => !existing.has(tag),
  );

  if (extraTags.length === 0) {
    return base || undefined;
  }
  const tagLine = extraTags.map((tag) => `#${tag}`).join(" ");
  return base ? `${base}\n\n${tagLine}` : tagLine;
}

/** Format byte size into a compact human-readable label. */
export function formatBytes(bytes: number): string {
  if (!Number.isFinite(bytes) || bytes <= 0) return "0 B";
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

/** Format an ISO-8601 timestamp concisely. */
export function formatDateTime(iso: string | null | undefined): string {
  if (!iso) return "Never";
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return iso;
  return date.toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    year: "numeric",
    hour: "numeric",
    minute: "2-digit",
  });
}
