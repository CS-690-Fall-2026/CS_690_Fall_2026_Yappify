# S-11 manual verification with the real Whisper model (Task 35)

Date: 2026-12-11. Machine: macOS 15 arm64, CPython 3.13.2, FFmpeg 9.1, faster-whisper 1.2.1,
CTranslate2 4.9.2, model `base` (multilingual), CPU, int8, 4 threads, `HF_HUB_OFFLINE=1`.

Method: a script outside the repository started a real `uvicorn app.main:app` with
`YAPPIFY_TRANSCRIPTION_ENGINE=faster-whisper` on a temporary database and drove the HTTP API
(docs/design/S-11.md §9.3). It was run three times; the last two runs (after the SQLite fix below)
gave the same results. Audio: a real 1.8 s WebM microphone recording, 42.6 s English and French
speech (macOS text-to-speech), 5 s digital silence, 5 s white noise.

| Check | Result |
| --- | --- |
| Engine off: clip saved before enabling | status `disabled`, no rows |
| Enabled: that clip is backfilled | completed, no speech (white noise) |
| Publish 42.6 s English clip | `201` in 0.3 s; transcript correct apart from "Yappify" → "Yapify"; `en` 0.993; about 5–6 s |
| API during inference | `/api/health` + audio download, max 0.1 s |
| Real WebM recording (S-1 endpoint) | "Hello, Hi", `en` 0.932 |
| French clip | correct French text, `fr` 0.998 |
| Silent clip | completed, `noSpeech: true`, `text: ""`, `language: null` |
| Creator transcript | unchanged ("Creator text.") |
| Restart | completed result identical; still shown with the engine off |
| Model not available (`small`, offline) | failed `ENGINE_UNAVAILABLE`, clip intact |
| Retry (T2) with `base` | `202`, then completed |
| `SIGKILL` during inference, restart | recovered and completed, `attempts: 2` |
| Peak RSS of the server process | 488–548 MB (52 MB before the model loads) |

## Problem found and fixed

The first runs hung: one request thread waited forever in `sqlite3Close` → `sqlite3WalClose` →
`unixLock` while another waited in `openDatabase` → `findReusableFd`. The Python here links Homebrew
SQLite **3.51.0**, which has a unix-VFS deadlock fixed in 3.51.2 (https://sqlite.org/news.html). A
stress script (3 threads opening and closing connections with short pauses) hung within 80 s on the
previous `db.py` and ran 32,135 operations without hanging after the fix, which serializes only the
raw `sqlite3.connect()` and `close()` calls (`backend/app/db.py`). An earlier interrupted test run that
hung for more than 9 minutes is consistent with the same deadlock. Upgrading SQLite to 3.51.2 or newer
also removes the underlying bug.

## Not verified

Windows, Linux and Intel macOS were not run (wheels resolve; see
`docs/design/S-11-dependency-verification.md`). The browser UI was verified with the fake engine
(`frontend/tests/acceptance/ac-11-transcription.spec.ts`), not with the real model.
