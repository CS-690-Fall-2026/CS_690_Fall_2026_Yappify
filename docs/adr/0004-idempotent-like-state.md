# ADR 0004: Make the Like Endpoint Idempotent and Return the Resulting State

- **Status:** accepted

## Context

The like control is a two-state toggle: a signed-in reader either has a like on a clip or does not.
The shipped API expressed the two transitions as `POST /api/clips/{clipId}/likes` (create, `409`
when a row already existed) and `DELETE /api/clips/{clipId}/likes` (remove, `404` when no row
existed). Neither response described the resulting state, so every client of the control had to
infer "already liked" or "already unliked" from an error code and keep its own copy of the count.

Two defects followed from that shape, both visible in the app:

- `SwipeFeedPlayer` kept the clip payload it had fetched and re-seeded the button from it whenever
  the reader swiped away and back, so a removed like reappeared as `Liked`; the next click sent
  `DELETE`, received `404 LIKE_NOT_FOUND`, and surfaced an error instead of toggling.
- Repeated clicks (and any retry after an unknown outcome) hit `409`/`404`, so correctness
  depended on a client-side reconciliation layer that had to distinguish a desired-state no-op
  from a real failure (unknown user, deleted clip, storage error). That layer is where silent
  failures hide.

## Options

| Option | Client cost | Failure surface | Contract cost |
| :--- | :--- | :--- | :--- |
| **A. Keep `POST`/`DELETE`; reconcile errors client-side** | Every caller re-implements the `409`/`404` → state mapping, plus a re-read for the count | Repeating a click can still error; a widened reconciliation can mask `401`/`500` | None |
| **B. Idempotent `PUT`/`DELETE` returning `{likedByMe, likeCount}`; remove `POST`** | One call, render the response; no arithmetic, no re-read, no error classification | Repeats and retries converge by construction; only real faults remain as errors | Amend §11, remove one verb, regenerate the OpenAPI export |
| **C. Keep `POST` as an alias of `PUT`** | Same as B | Same as B | Two verbs for one transition, permanent ambiguity |

## Decision

We chose **Option B**: `PUT /api/clips/{clipId}/likes` ensures the caller's like exists (`201`
created, `200` already), `DELETE` ensures it does not (`200` either way), and both return
`{likedByMe, likeCount}` with the count read inside the same write transaction. `POST` is removed
rather than aliased, because this repository has exactly one client and a second verb with
different semantics would be a compatibility shim (Option C).

- **Decided by:** the operator (student) on 2026-12-11, who authorized the amendment with
  "POST can be removed but please make sure all documentation and everything is cohesive after."
  The team's blanket approval was relayed by the operator ("The team is automatically approving
  me"); no teammate reviewed this text directly.

## Consequences

### What gets easier

- **A toggle is a toggle.** Double clicks, stale cards, and retries after an unknown outcome all
  converge on the requested state; the client has no `409`/`404 LIKE_NOT_FOUND` branch to
  mis-handle and no reason to keep a second copy of the count.
- **Count truth moves to the server.** `COUNT(*)` inside the write transaction is the committed
  state, so the UI renders an authoritative number instead of applying `±1` to a possibly stale
  payload.
- **One failure vocabulary.** `401`, `404 CLIP_NOT_FOUND` and `500` mean exactly what they say;
  a reconciliation rule can no longer swallow a storage or auth failure.

### What gets harder (and future costs)

- **A removed verb.** Any out-of-tree consumer of `POST /api/clips/{clipId}/likes` breaks; within
  this repository the only caller was the typed client, which moves to `PUT`.
- **A snapshot count.** The returned `likeCount` describes commit time; another reader's like
  arriving afterwards is picked up on the next feed fetch, not pushed into an open card.
- **One extra `COUNT(*)` per mutation.** It uses the same access path the feed summary already
  uses, so the added cost is one small scan per like/unlike.
- **`DELETE /api/likes/{likeId}` stays non-idempotent** (`404` for a missing id). It addresses a
  row by id rather than expressing desired state, and nothing in the UI uses it; unifying it is a
  separate decision with no current caller.
