# Deliverable 7 — fresh-clone check

Runner: omp agent session on the same machine (not a team member; the README was written by teammates, so a human teammate re-run remains desirable); performed 2026-12-08T13:53:24-05:00.
Clone: `git clone /home/TacticalTaco/school/CS690/group-project /tmp/yappify-fresh-135115` at commit `d9d556c3d65afcc20949ce83aeed0b153d03e44e`.
Platform: Linux 7.3.4-arch1-2 x86_64, Node v26.14.0, npm 11.21.3, Python 3.14.10, FFmpeg n9.1.

Every command below was run in the clone, in README order, with no edits to the clone.

```text
$ make install
cd frontend && npm ci && npx playwright install chromium

added 213 packages in 2s
BEWARE: your OS is not officially supported by Playwright; downloading fallback build for ubuntu24.04-x64.
BEWARE: your OS is not officially supported by Playwright; downloading fallback build for ubuntu24.04-x64.
BEWARE: your OS is not officially supported by Playwright; downloading fallback build for ubuntu24.04-x64.
cd backend && python3 -m venv .venv && .venv/bin/python -m pip install -r requirements.txt
Collecting fastapi==0.165.2 (from -r requirements.txt (line 6))
  Using cached fastapi-0.165.2-py3-none-any.whl.metadata (27 kB)
Collecting pydantic==2.14.4 (from -r requirements.txt (line 7))
  Using cached pydantic-2.14.4-py3-none-any.whl.metadata (143 kB)
Collecting uvicorn==0.55.0 (from -r requirements.txt (line 8))
  Using cached uvicorn-0.55.0-py3-none-any.whl.metadata (6.8 kB)
Collecting httpx==0.29.0 (from -r requirements.txt (line 11))
  Using cached httpx-0.29.0-py3-none-any.whl.metadata (7.1 kB)
Collecting hypothesis==6.170.28 (from -r requirements.txt (line 12))
  Using cached hypothesis-6.170.28-cp314-cp314-manylinux2014_x86_64.manylinux_2_17_x86_64.whl.metadata (5.6 kB)
Collecting pytest==9.2.0 (from -r requirements.txt (line 13))
  Using cached pytest-9.2.0-py3-none-any.whl.metadata (7.9 kB)
Collecting pytest-cov==7.1.0 (from -r requirements.txt (line 14))
  Using cached pytest_cov-7.1.0-py3-none-any.whl.metadata (32 kB)
Collecting annotated-doc==0.0.7 (from -r requirements.txt (line 17))
  Using cached annotated_doc-0.0.7-py3-none-any.whl.metadata (6.4 kB)
Collecting annotated-types==0.8.0 (from -r requirements.txt (line 18))
  Using cached annotated_types-0.8.0-py3-none-any.whl.metadata (15 kB)
Collecting anyio==4.16.0 (from -r requirements.txt (line 19))
  Using cached anyio-4.16.0-py3-none-any.whl.metadata (4.7 kB)
Collecting certifi==2026.11.20 (from -r requirements.txt (line 20))
  Using cached certifi-2026.11.20-py3-none-any.whl.metadata (2.5 kB)
Collecting click==8.5.1 (from -r requirements.txt (line 21))
  Using cached click-8.5.1-py3-none-any.whl.metadata (2.6 kB)
Collecting coverage==7.18.0 (from -r requirements.txt (line 22))
  Using cached coverage-7.18.0-cp314-cp314-manylinux1_x86_64.manylinux_2_28_x86_64.manylinux_2_5_x86_64.whl.metadata (8.3 kB)
Collecting h11==0.16.0 (from -r requirements.txt (line 23))
  Using cached h11-0.16.0-py3-none-any.whl.metadata (8.3 kB)
Collecting httpcore==1.0.9 (from -r requirements.txt (line 24))
  Using cached httpcore-1.0.9-py3-none-any.whl.metadata (21 kB)
Collecting idna==3.21 (from -r requirements.txt (line 25))
  Using cached idna-3.21-py3-none-any.whl.metadata (7.2 kB)
Collecting iniconfig==2.3.1 (from -r requirements.txt (line 26))
  Using cached iniconfig-2.3.1-py3-none-any.whl.metadata (2.8 kB)
Collecting opentelemetry-api==1.46.1 (from -r requirements.txt (line 27))
  Using cached opentelemetry_api-1.46.1-py3-none-any.whl.metadata (1.5 kB)
Collecting packaging==26.4 (from -r requirements.txt (line 28))
  Using cached packaging-26.4-py3-none-any.whl.metadata (3.5 kB)
Collecting pluggy==1.7.0 (from -r requirements.txt (line 29))
  Using cached pluggy-1.7.0-py3-none-any.whl.metadata (5.0 kB)
Collecting pydantic_core==2.50.5 (from -r requirements.txt (line 30))
  Using cached pydantic_core-2.50.5-cp314-cp314-manylinux2014_x86_64.manylinux_2_17_x86_64.whl.metadata (6.6 kB)
Collecting Pygments==2.21.0 (from -r requirements.txt (line 31))
  Using cached pygments-2.21.0-py3-none-any.whl.metadata (2.5 kB)
Collecting sortedcontainers==2.4.0 (from -r requirements.txt (line 32))
  Using cached sortedcontainers-2.4.0-py2.py3-none-any.whl.metadata (10 kB)
Collecting starlette==1.10.0 (from -r requirements.txt (line 33))
  Using cached starlette-1.10.0-py3-none-any.whl.metadata (6.6 kB)
Collecting typing-inspection==0.4.5 (from -r requirements.txt (line 34))
  Using cached typing_inspection-0.4.5-py3-none-any.whl.metadata (2.6 kB)
Collecting typing_extensions==4.16.0 (from -r requirements.txt (line 35))
  Using cached typing_extensions-4.16.0-py3-none-any.whl.metadata (3.3 kB)
Using cached fastapi-0.165.2-py3-none-any.whl (160 kB)
Using cached pydantic-2.14.4-py3-none-any.whl (494 kB)
Using cached uvicorn-0.55.0-py3-none-any.whl (87 kB)
Using cached httpx-0.29.0-py3-none-any.whl (73 kB)
Using cached httpcore-1.0.9-py3-none-any.whl (78 kB)
Using cached hypothesis-6.170.28-cp314-cp314-manylinux2014_x86_64.manylinux_2_17_x86_64.whl (1.2 MB)
Using cached sortedcontainers-2.4.0-py2.py3-none-any.whl (29 kB)
Using cached pytest-9.2.0-py3-none-any.whl (411 kB)
Using cached pluggy-1.7.0-py3-none-any.whl (27 kB)
Using cached pytest_cov-7.1.0-py3-none-any.whl (22 kB)
Using cached annotated_doc-0.0.7-py3-none-any.whl (5.3 kB)
Using cached annotated_types-0.8.0-py3-none-any.whl (13 kB)
Using cached anyio-4.16.0-py3-none-any.whl (134 kB)
Using cached certifi-2026.11.20-py3-none-any.whl (127 kB)
Using cached click-8.5.1-py3-none-any.whl (126 kB)
Using cached coverage-7.18.0-cp314-cp314-manylinux1_x86_64.manylinux_2_28_x86_64.manylinux_2_5_x86_64.whl (266 kB)
Using cached h11-0.16.0-py3-none-any.whl (37 kB)
Using cached idna-3.21-py3-none-any.whl (69 kB)
Using cached iniconfig-2.3.1-py3-none-any.whl (7.6 kB)
Using cached opentelemetry_api-1.46.1-py3-none-any.whl (65 kB)
Using cached packaging-26.4-py3-none-any.whl (140 kB)
Using cached pydantic_core-2.50.5-cp314-cp314-manylinux2014_x86_64.manylinux_2_17_x86_64.whl (2.3 MB)
Using cached pygments-2.21.0-py3-none-any.whl (1.3 MB)
Using cached starlette-1.10.0-py3-none-any.whl (80 kB)
Using cached typing_inspection-0.4.5-py3-none-any.whl (14 kB)
Using cached typing_extensions-4.16.0-py3-none-any.whl (45 kB)
Installing collected packages: sortedcontainers, typing_extensions, Pygments, pluggy, packaging, iniconfig, idna, hypothesis, h11, coverage, click, certifi, annotated-types, annotated-doc, uvicorn, typing-inspection, pytest, pydantic_core, opentelemetry-api, httpcore, anyio, starlette, pytest-cov, pydantic, httpx, fastapi

Successfully installed Pygments-2.21.0 annotated-doc-0.0.7 annotated-types-0.8.0 anyio-4.16.0 certifi-2026.11.20 click-8.5.1 coverage-7.18.0 fastapi-0.165.2 h11-0.16.0 httpcore-1.0.9 httpx-0.29.0 hypothesis-6.170.28 idna-3.21 iniconfig-2.3.1 opentelemetry-api-1.46.1 packaging-26.4 pluggy-1.7.0 pydantic-2.14.4 pydantic_core-2.50.5 pytest-9.2.0 pytest-cov-7.1.0 sortedcontainers-2.4.0 starlette-1.10.0 typing-inspection-0.4.5 typing_extensions-4.16.0 uvicorn-0.55.0
EXIT:0

$ make test
./scripts/test.sh
........................................................................ [ 96%]
...                                                                      [100%]
=============================== warnings summary ===============================
backend/.venv/lib/python3.14/site-packages/fastapi/testclient.py:1
  /tmp/yappify-fresh-135115/backend/.venv/lib/python3.14/site-packages/fastapi/testclient.py:1: StarletteDeprecationWarning: Using `httpx` with `starlette.testclient` is deprecated; install `httpx2` instead.
    from starlette.testclient import TestClient as TestClient  # noqa

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
75 passed, 1 warning in 19.46s
........................................................................ [ 96%]
...                                                                      [100%]
=============================== warnings summary ===============================
tests/api/test_ac01_ac07_audio.py::test_ac01_ac07_audio_bytes_roundtrip_identical
  /tmp/yappify-fresh-135115/backend/.venv/lib/python3.14/site-packages/fastapi/testclient.py:1: StarletteDeprecationWarning: Using `httpx` with `starlette.testclient` is deprecated; install `httpx2` instead.
    from starlette.testclient import TestClient as TestClient  # noqa

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
75 passed, 1 warning in 9.86s

> test
> playwright test

[WebServer] [test-backend] ffmpeg version n9.1 Copyright (c) 2000-2026 the FFmpeg developers
[WebServer] [test-backend] ffprobe version n9.1 Copyright (c) 2007-2026 the FFmpeg developers
[WebServer] [test-backend] Python 3.14.10
[WebServer] [test-backend] port 8001, temporary database /tmp/yappify-test-backend-3WBxuB/test.db
[WebServer] INFO:     Started server process [3334294]
[WebServer] INFO:     Waiting for application startup.
[WebServer] INFO:     Application startup complete.
[WebServer] INFO:     Uvicorn running on http://127.0.0.1:8001 (Press CTRL+C to quit)
[WebServer] INFO:     127.0.0.1:58984 - "GET /api/health HTTP/1.1" 200 OK
[WebServer] (node:3334317) Warning: The 'NO_COLOR' env is ignored due to the 'FORCE_COLOR' env being set.
[WebServer] (Use `node --trace-warnings ...` to show where the warning was created)

Running 60 tests using 1 worker

(node:3334368) Warning: The 'NO_COLOR' env is ignored due to the 'FORCE_COLOR' env being set.
(Use `node --trace-warnings ...` to show where the warning was created)
[WebServer] INFO:     127.0.0.1:58996 - "POST /api/test/reset HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:59000 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:59012 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:59024 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:59034 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:59048 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:59060 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:59068 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:59078 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:59090 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:59100 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:59114 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:59122 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:59132 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:59134 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:59138 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:59148 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:59156 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:59162 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
  ✓   1 [reset-ac01] › tests/e2e-setup/reset.setup.ts:23:1 › reset test backend state (2.2s)
(node:3334395) Warning: The 'NO_COLOR' env is ignored due to the 'FORCE_COLOR' env being set.
(Use `node --trace-warnings ...` to show where the warning was created)
[WebServer] INFO:     127.0.0.1:59174 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:59186 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:59166 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:59190 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:59202 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
  ✓   2 [ac01] › tests/acceptance/ac-01-record.spec.ts:39:1 › test_ac1_record_and_stop_displays_playback (350ms)
(node:3334584) Warning: The 'NO_COLOR' env is ignored due to the 'FORCE_COLOR' env being set.
(Use `node --trace-warnings ...` to show where the warning was created)
[WebServer] INFO:     127.0.0.1:59212 - "POST /api/test/reset HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:59218 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:59230 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:59234 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:59248 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:59250 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:59260 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:59270 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:59276 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:59288 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:59300 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:59316 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:59328 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:59330 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:59342 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:59352 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:59354 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:59356 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:59372 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
  ✓   3 [reset-ac07] › tests/e2e-setup/reset.setup.ts:23:1 › reset test backend state (2.1s)
(node:3334716) Warning: The 'NO_COLOR' env is ignored due to the 'FORCE_COLOR' env being set.
(Use `node --trace-warnings ...` to show where the warning was created)
[WebServer] INFO:     127.0.0.1:52462 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:52454 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:52442 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:52440 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:52464 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:52474 - "POST /api/uploads?fileName=tone.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:52482 - "GET /api/clips/clip-2/audio HTTP/1.1" 200 OK
  ✓   4 [ac07] › tests/acceptance/ac-07-upload.spec.ts:30:1 › test_ac7_valid_audio_upload_displays_playback (416ms)
(node:3334853) Warning: The 'NO_COLOR' env is ignored due to the 'FORCE_COLOR' env being set.
(Use `node --trace-warnings ...` to show where the warning was created)
[WebServer] INFO:     127.0.0.1:52488 - "POST /api/test/reset HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:52504 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:52516 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:52520 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:52522 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:52532 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:52544 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:52546 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:52548 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:52560 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:52566 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:52574 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:52576 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:52590 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:52592 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:52596 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:52598 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:52612 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:52626 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
  ✓   5 [reset-rest] › tests/e2e-setup/reset.setup.ts:23:1 › reset test backend state (2.1s)
(node:3334895) Warning: The 'NO_COLOR' env is ignored due to the 'FORCE_COLOR' env being set.
(Use `node --trace-warnings ...` to show where the warning was created)
[WebServer] INFO:     127.0.0.1:52642 - "POST /api/test/reset HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:52670 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:52682 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:52654 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:52648 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:52692 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:52704 - "POST /api/uploads?fileName=persist.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:52714 - "GET /api/clips/clip-3/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:52746 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:52728 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:52758 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:52744 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:52772 - "GET /api/clips/clip-3/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:52764 - "GET /api/clips/clip-3/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:52780 - "DELETE /api/uploads/current HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:52786 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:52782 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:52790 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:52798 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
  ✓   6 [chromium] › tests/integration/persistence.integration.spec.ts:74:3 › 5b persistence: uploads (AC-07) › an accepted upload survives a page reload, and Remove survives a reload (605ms)
[WebServer] INFO:     127.0.0.1:52810 - "POST /api/test/reset HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:52836 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:52828 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:52852 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:52818 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:52862 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:52876 - "POST /api/uploads?fileName=first.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:52890 - "GET /api/clips/clip-4/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:52894 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:52908 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:52928 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:52936 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:52924 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:52946 - "GET /api/clips/clip-4/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:52960 - "GET /api/clips/clip-4/audio HTTP/1.1" 200 OK
  ✓   7 [chromium] › tests/integration/persistence.integration.spec.ts:88:3 › 5b persistence: uploads (AC-07) › a server rejection keeps the existing clip on screen and on the server (561ms)
[WebServer] INFO:     127.0.0.1:52964 - "POST /api/test/reset HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:52994 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:52978 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:52972 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53002 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53014 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53016 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53022 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53034 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53048 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53058 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53070 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53078 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53080 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53084 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
  ✓   8 [chromium] › tests/integration/persistence.integration.spec.ts:113:3 › 5b persistence: uploads (AC-07) › each API error code maps to the documented frontend error class and message (309ms)
[WebServer] INFO:     127.0.0.1:53092 - "POST /api/test/reset HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:53112 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53108 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53134 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53128 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53148 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53164 - "POST /api/uploads?fileName=first.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:53178 - "GET /api/clips/clip-5/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:53180 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:53190 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:53204 - "GET /api/uploads/current HTTP/1.1" 200 OK
  ✓   9 [chromium] › tests/integration/persistence.integration.spec.ts:161:3 › 5b persistence: uploads (AC-07) › a request that never reached the server is reported as unconfirmed, never as saved or failed (499ms)
[WebServer] INFO:     127.0.0.1:53210 - "POST /api/test/reset HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:53246 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53212 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53220 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53234 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53254 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53262 - "POST /api/uploads?fileName=first.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:53268 - "GET /api/clips/clip-6/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:53278 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:53292 - "POST /api/uploads?fileName=second.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:53296 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:53304 - "GET /api/clips/clip-7/audio HTTP/1.1" 200 OK
  ✓  10 [chromium] › tests/integration/persistence.integration.spec.ts:182:3 › 5b persistence: uploads (AC-07) › a lost response after the server committed is reconciled as saved (579ms)
[WebServer] INFO:     127.0.0.1:53312 - "POST /api/test/reset HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:53352 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53344 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53328 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53326 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53368 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53382 - "POST /api/uploads?fileName=lost.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:53392 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:53396 - "GET /api/clips/clip-8/audio HTTP/1.1" 200 OK
  ✓  11 [chromium] › tests/integration/persistence.integration.spec.ts:194:3 › 5b persistence: uploads (AC-07) › when the backend cannot be read after a lost response, Check again confirms it later (438ms)
[WebServer] INFO:     127.0.0.1:53410 - "POST /api/test/reset HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:53454 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53442 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53444 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53426 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53464 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53468 - "POST /api/uploads?fileName=noaudio.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:53482 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:53494 - "GET /api/clips/clip-9/audio HTTP/1.1" 200 OK
  ✓  12 [chromium] › tests/integration/persistence.integration.spec.ts:214:3 › 5b persistence: uploads (AC-07) › a saved upload whose audio cannot be downloaded is shown as saved, and Retry loads it (438ms)
[WebServer] INFO:     127.0.0.1:53510 - "POST /api/test/reset HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:53554 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53538 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53522 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53530 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53570 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53582 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53596 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53590 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53610 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53616 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
  ✓  13 [chromium] › tests/integration/persistence.integration.spec.ts:232:3 › 5b persistence: uploads (AC-07) › shows a loading state while the saved clip loads, and an alert if loading fails (1.6s)
[WebServer] INFO:     127.0.0.1:53620 - "POST /api/test/reset HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:53634 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53642 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53662 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53650 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55310 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55324 - "POST /api/recordings HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:55352 - "GET /api/recordings/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:55366 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55350 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55340 - "GET /api/recordings/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:55382 - "GET /api/clips/clip-10/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:55368 - "GET /api/clips/clip-10/audio HTTP/1.1" 200 OK
  ✓  14 [chromium] › tests/integration/persistence.integration.spec.ts:264:3 › 5b persistence: recordings (AC-01) › a completed recording is saved and is playable after a reload (2.1s)
[WebServer] INFO:     127.0.0.1:55398 - "POST /api/test/reset HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:55444 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55422 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55436 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55406 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55448 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
  ✓  15 [chromium] › tests/integration/persistence.integration.spec.ts:274:3 › 5b persistence: recordings (AC-01) › a rejected save keeps local playback and says the recording was not saved (1.8s)
[WebServer] INFO:     127.0.0.1:55458 - "POST /api/test/reset HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:55504 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55472 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55488 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55478 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55520 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55528 - "POST /api/recordings HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:55534 - "GET /api/recordings/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:55544 - "POST /api/recordings HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:55546 - "GET /api/recordings/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:55548 - "GET /api/clips/clip-12/audio HTTP/1.1" 200 OK
  ✓  16 [chromium] › tests/integration/persistence.integration.spec.ts:292:3 › 5b persistence: recordings (AC-01) › saves from one tab are serialized: the second POST starts only after the first finished (1.1s)
[WebServer] INFO:     127.0.0.1:55556 - "POST /api/test/reset HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:55580 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55562 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55566 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55588 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55590 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55596 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55604 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55620 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
  ✓  17 [chromium] › tests/integration/persistence.integration.spec.ts:339:3 › 5b persistence: recordings (AC-01) › an unconfirmed save keeps newer saves unsent; an inconclusive check never releases them (2.2s)
[WebServer] INFO:     127.0.0.1:55628 - "POST /api/test/reset HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:55648 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55638 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55634 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55658 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55662 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55678 - "POST /api/recordings HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:55688 - "GET /api/recordings/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:55692 - "GET /api/clips/clip-13/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:55702 - "GET /api/recordings/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:55710 - "POST /api/recordings HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:55718 - "GET /api/recordings/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:55730 - "GET /api/clips/clip-14/audio HTTP/1.1" 200 OK
  ✓  18 [chromium] › tests/integration/persistence.integration.spec.ts:405:3 › 5b persistence: recordings (AC-01) › a blocked queue is released only when check() confirms the earlier save (1.4s)
[WebServer] INFO:     127.0.0.1:55734 - "POST /api/test/reset HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:55748 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55740 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55780 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55764 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55790 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55804 - "POST /api/recordings HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:55808 - "GET /api/recordings/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:55812 - "GET /api/clips/clip-15/audio HTTP/1.1" 200 OK
  ✓  19 [chromium] › tests/integration/persistence.integration.spec.ts:481:3 › 5b persistence: recordings (AC-01) › a recording whose response was lost after the server committed is confirmed, not blocked (280ms)
(node:3335674) Warning: The 'NO_COLOR' env is ignored due to the 'FORCE_COLOR' env being set.
(Use `node --trace-warnings ...` to show where the warning was created)
[WebServer] INFO:     127.0.0.1:55828 - "POST /api/test/reset HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:55848 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55842 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55844 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55858 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55860 - "DELETE /api/uploads/current HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:55874 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55880 - "POST /api/uploads?fileName=tone-integration.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:55890 - "GET /api/clips/clip-16/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:55894 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:55910 - "GET /api/clips/clip-16/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:55920 - "GET /api/users/me HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:55924 - "DELETE /api/uploads/current HTTP/1.1" 204 No Content
  ✓  20 [chromium] › tests/integration/upload.integration.spec.ts:28:3 › S-7 integration: uploadAudio + clips data module › valid upload passes uploadAudio, stores UnpublishedClip in clips.ts, and loads playable audio (317ms)
[WebServer] INFO:     127.0.0.1:55934 - "POST /api/test/reset HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:55956 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55966 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55980 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55948 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55984 - "DELETE /api/uploads/current HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:56000 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:56008 - "POST /api/uploads?fileName=first.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:56020 - "GET /api/clips/clip-17/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:56026 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:56040 - "GET /api/clips/clip-17/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:56052 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:56064 - "POST /api/uploads?fileName=second.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:56068 - "GET /api/clips/clip-18/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:56084 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:56088 - "GET /api/clips/clip-18/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:56104 - "DELETE /api/uploads/current HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:56106 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
  ✓  21 [chromium] › tests/integration/upload.integration.spec.ts:121:3 › S-7 integration: uploadAudio + clips data module › rejected upload preserves stored clip; second valid upload replaces it with new id; remove clears store (455ms)
(node:3335876) Warning: The 'NO_COLOR' env is ignored due to the 'FORCE_COLOR' env being set.
(Use `node --trace-warnings ...` to show where the warning was created)
[WebServer] INFO:     127.0.0.1:56138 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:56118 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:56128 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:56130 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
  ✓  22 [chromium] › tests/property/upload.property.spec.ts:75:3 › S-7 §6 property-based tests › §6 Invariant: every accepted upload has a permitted format and finite duration in (0, MAX_CLIP_DURATION] (540ms)
[WebServer] INFO:     127.0.0.1:56148 - "POST /api/test/reset HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:56164 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:56154 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:56178 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:56184 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:56186 - "DELETE /api/uploads/current HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:56202 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:56214 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:56222 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:56238 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:56242 - "POST /api/uploads?fileName=seq-1.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:56254 - "GET /api/clips/clip-19/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:56268 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:56272 - "GET /api/clips/clip-19/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:56282 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:56288 - "GET /api/clips/clip-19/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:56300 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:56314 - "GET /api/clips/clip-19/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:56330 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:56340 - "GET /api/clips/clip-19/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:47996 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48012 - "GET /api/clips/clip-19/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48024 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48036 - "GET /api/clips/clip-19/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48052 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48068 - "POST /api/uploads?fileName=seq-4.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:48076 - "GET /api/clips/clip-20/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48082 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48098 - "GET /api/clips/clip-20/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48102 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48118 - "GET /api/clips/clip-20/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48120 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48126 - "GET /api/clips/clip-20/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48136 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48144 - "GET /api/clips/clip-20/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48152 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48168 - "GET /api/clips/clip-20/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48172 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48184 - "GET /api/clips/clip-20/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48192 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48200 - "POST /api/uploads?fileName=seq-7.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:48216 - "GET /api/clips/clip-21/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48222 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48230 - "GET /api/clips/clip-21/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48246 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48250 - "GET /api/clips/clip-21/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48256 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48262 - "GET /api/clips/clip-21/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48274 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48286 - "GET /api/clips/clip-21/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48292 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48298 - "GET /api/clips/clip-21/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48300 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48306 - "GET /api/clips/clip-21/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48322 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48334 - "POST /api/uploads?fileName=seq-10.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:48350 - "GET /api/clips/clip-22/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48352 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48366 - "GET /api/clips/clip-22/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48382 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48384 - "GET /api/clips/clip-22/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48386 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48390 - "GET /api/clips/clip-22/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48406 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48420 - "GET /api/clips/clip-22/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48430 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48436 - "GET /api/clips/clip-22/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48444 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48448 - "GET /api/clips/clip-22/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48450 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48458 - "POST /api/uploads?fileName=seq-13.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:48468 - "GET /api/clips/clip-23/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48470 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48480 - "GET /api/clips/clip-23/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48494 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48498 - "GET /api/clips/clip-23/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48508 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48514 - "GET /api/clips/clip-23/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48526 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48532 - "GET /api/clips/clip-23/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48538 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48552 - "GET /api/clips/clip-23/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48568 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48576 - "GET /api/clips/clip-23/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48578 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48590 - "POST /api/uploads?fileName=seq-16.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:48598 - "GET /api/clips/clip-24/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48602 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48608 - "GET /api/clips/clip-24/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48616 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48632 - "GET /api/clips/clip-24/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48634 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48638 - "GET /api/clips/clip-24/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48652 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48668 - "GET /api/clips/clip-24/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48684 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48688 - "GET /api/clips/clip-24/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48704 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48712 - "GET /api/clips/clip-24/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48716 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48726 - "POST /api/uploads?fileName=seq-19.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:48728 - "GET /api/clips/clip-25/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48736 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48738 - "GET /api/clips/clip-25/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48746 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48758 - "GET /api/clips/clip-25/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48774 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48784 - "GET /api/clips/clip-25/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48788 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48792 - "GET /api/clips/clip-25/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48800 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48810 - "GET /api/clips/clip-25/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48820 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48826 - "GET /api/clips/clip-25/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48834 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48850 - "POST /api/uploads?fileName=seq-22.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:48854 - "GET /api/clips/clip-26/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48870 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48874 - "GET /api/clips/clip-26/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48876 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48884 - "GET /api/clips/clip-26/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48898 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48906 - "GET /api/clips/clip-26/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48920 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48930 - "GET /api/clips/clip-26/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48936 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48950 - "GET /api/clips/clip-26/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48962 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48974 - "GET /api/clips/clip-26/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48990 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:48994 - "POST /api/uploads?fileName=seq-25.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:49008 - "GET /api/clips/clip-27/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:49020 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:49024 - "GET /api/clips/clip-27/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:49040 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:49056 - "GET /api/clips/clip-27/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:49068 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:49082 - "GET /api/clips/clip-27/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:49098 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:49108 - "GET /api/clips/clip-27/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:49124 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:49138 - "GET /api/clips/clip-27/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:49154 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:49168 - "GET /api/clips/clip-27/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:49172 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:49178 - "POST /api/uploads?fileName=seq-28.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:49182 - "GET /api/clips/clip-28/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:49196 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:49198 - "GET /api/clips/clip-28/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:49204 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:49208 - "GET /api/clips/clip-28/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:49212 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:49214 - "GET /api/clips/clip-28/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:49216 - "DELETE /api/uploads/current HTTP/1.1" 204 No Content
  ✓  23 [chromium] › tests/property/upload.property.spec.ts:164:3 › S-7 §6 property-based tests › §6 Postconditions: rejected uploads never mutate or create a clip in clips.ts across arbitrary sequences (2.8s)
[WebServer] INFO:     127.0.0.1:49238 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:49230 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:49246 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:49228 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
  ✓  24 [chromium] › tests/property/upload.property.spec.ts:272:3 › S-7 §6 property-based tests › §6 Preconditions: unreadable, undecodable, or non-permitted-format inputs are never accepted (244ms)
[WebServer] INFO:     127.0.0.1:49282 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:49266 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:49254 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:49288 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
  ✓  25 [chromium] › tests/rules/upload-rules.spec.ts:66:3 › controls › unsupported .ogg is rejected (d4, d9) @controls (186ms)
[WebServer] INFO:     127.0.0.1:49300 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:49322 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:49330 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:49314 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
  ✓  26 [chromium] › tests/rules/upload-rules.spec.ts:71:3 › controls › audio-only .mp4 is rejected (d9) @controls (170ms)
[WebServer] INFO:     127.0.0.1:49358 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:49356 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:49350 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:49334 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
  ✓  27 [chromium] › tests/rules/upload-rules.spec.ts:76:3 › controls › .wav with conflicting MIME audio/mpeg is rejected (d9) @controls (176ms)
[WebServer] INFO:     127.0.0.1:49394 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:49372 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:49386 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:49378 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
  ✓  28 [chromium] › tests/rules/upload-rules.spec.ts:81:3 › controls › file over 20 MB is rejected (d11) @controls (2.2s)
[WebServer] INFO:     127.0.0.1:49442 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:49430 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:49420 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:49404 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
  ✓  29 [chromium] › tests/rules/upload-rules.spec.ts:90:3 › controls › undecodable .wav is rejected as invalid audio (d3, d12) @controls (203ms)
[WebServer] INFO:     127.0.0.1:49464 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:49478 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:49448 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:49450 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
  ✓  30 [chromium] › tests/rules/upload-rules.spec.ts:95:3 › controls › 61 s WAV is rejected (d5, d10) @controls (286ms)
[WebServer] INFO:     127.0.0.1:49508 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:49530 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:49518 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:49492 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
  ✓  31 [chromium] › tests/rules/upload-rules.spec.ts:100:3 › controls › 60.04 s WAV is rejected; duration is not rounded (d10) @controls (287ms)
[WebServer] INFO:     127.0.0.1:49556 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:49544 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:49562 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:49572 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
  ✓  32 [chromium] › tests/rules/upload-rules.spec.ts:105:3 › controls › valid file without ownership confirmation is rejected (d13) @controls (144ms)
[WebServer] INFO:     127.0.0.1:49604 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:49578 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:49594 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:49580 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
  ✓  33 [chromium] › tests/rules/upload-rules.spec.ts:110:3 › controls › confirmation unchecked on load and file input labelled (d13, d15) @controls (126ms)
[WebServer] INFO:     127.0.0.1:49612 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:49632 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:49618 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:49610 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:49646 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:49662 - "POST /api/uploads?fileName=tone.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:49676 - "GET /api/clips/clip-29/audio HTTP/1.1" 200 OK
  ✓  34 [chromium] › tests/rules/upload-rules.spec.ts:117:3 › controls › controls are disabled while checking audio (d11) @controls (379ms)
[WebServer] INFO:     127.0.0.1:49692 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:49706 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:49720 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:49696 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:49746 - "GET /api/clips/clip-29/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:49730 - "GET /api/clips/clip-29/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:49748 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:49758 - "POST /api/uploads?fileName=minute.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:49760 - "GET /api/clips/clip-30/audio HTTP/1.1" 200 OK
  ✓  35 [chromium] › tests/rules/upload-rules.spec.ts:149:3 › display › 60.00 s WAV is accepted and shows 1:00 (d5, d10, d15) @display (462ms)
[WebServer] INFO:     127.0.0.1:49772 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:49796 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:49788 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:49806 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:49820 - "GET /api/clips/clip-30/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:49826 - "GET /api/clips/clip-30/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:49836 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:49852 - "POST /api/uploads?fileName=good.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:49860 - "GET /api/clips/clip-31/audio HTTP/1.1" 200 OK
  ✓  36 [chromium] › tests/rules/upload-rules.spec.ts:155:3 › display › rejected file leaves the previous clip in place (d11, d12) @display (381ms)
[WebServer] INFO:     127.0.0.1:49882 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:49864 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:49876 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:49874 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:49886 - "GET /api/clips/clip-31/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:49892 - "GET /api/clips/clip-31/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:49894 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:49910 - "POST /api/uploads?fileName=first.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:49912 - "GET /api/clips/clip-32/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:49916 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:49930 - "POST /api/uploads?fileName=second.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:49940 - "GET /api/clips/clip-33/audio HTTP/1.1" 200 OK
  ✓  37 [chromium] › tests/rules/upload-rules.spec.ts:164:3 › display › second valid upload replaces the first (d11) @display (564ms)
[WebServer] INFO:     127.0.0.1:49944 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:49950 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:49954 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:49952 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:49964 - "GET /api/clips/clip-33/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:49958 - "GET /api/clips/clip-33/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:49980 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:49984 - "POST /api/uploads?fileName=keep.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:49992 - "GET /api/clips/clip-34/audio HTTP/1.1" 200 OK
  ✓  38 [chromium] › tests/rules/upload-rules.spec.ts:173:3 › display › cancelled selection leaves the clip unchanged (d11, §7 case 4) @display (364ms)
[WebServer] INFO:     127.0.0.1:50008 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:50032 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:50042 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:50016 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:50052 - "GET /api/clips/clip-34/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:50066 - "GET /api/clips/clip-34/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:50072 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:50074 - "POST /api/uploads?fileName=gone.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:50090 - "GET /api/clips/clip-35/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:50096 - "DELETE /api/uploads/current HTTP/1.1" 204 No Content
  ✓  39 [chromium] › tests/rules/upload-rules.spec.ts:182:3 › display › Remove clears the clip and its audio element (d15) @display (398ms)
[WebServer] INFO:     127.0.0.1:50110 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:50128 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:50112 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:50142 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
  ✓  40 [chromium] › tests/unit/upload-mutation-kills.unit.spec.ts:91:3 › AC-7 S-7 boundary and mutation-kill unit tests › AC-7 (d9): uploadAudio accepts valid .wav file when file.type is empty string (117ms)
[WebServer] INFO:     127.0.0.1:50182 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:50166 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:50154 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:50144 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
  ✓  41 [chromium] › tests/unit/upload-mutation-kills.unit.spec.ts:110:3 › AC-7 S-7 boundary and mutation-kill unit tests › AC-7 (d5, d10): uploadAudio accepts exact 60.00 s WAV boundary with unpublished status (151ms)
[WebServer] INFO:     127.0.0.1:50190 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:50194 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:50212 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:50206 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
  ✓  42 [chromium] › tests/unit/upload-mutation-kills.unit.spec.ts:130:3 › AC-7 S-7 boundary and mutation-kill unit tests › AC-7 (d11): uploadAudio accepts exact MAX_UPLOAD_BYTES (20 MB) WAV file (296ms)
[WebServer] INFO:     127.0.0.1:50218 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:50224 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:50240 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:50250 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
  ✓  43 [chromium] › tests/unit/upload-mutation-kills.unit.spec.ts:177:3 › AC-7 S-7 boundary and mutation-kill unit tests › AC-7 (d9, d12): uploadAudio rejects with InvalidAudioError when canPlayType returns empty string (113ms)
[WebServer] INFO:     127.0.0.1:50262 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:50264 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:50266 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:50272 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
  ✓  44 [chromium] › tests/unit/upload-mutation-kills.unit.spec.ts:230:3 › AC-7 S-7 boundary and mutation-kill unit tests › AC-7 (d10, d12): uploadAudio rejects with InvalidAudioError on metadata timeout and cleans up URL and timer (115ms)
[WebServer] INFO:     127.0.0.1:50302 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:50318 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:50288 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:50310 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
  ✓  45 [chromium] › tests/unit/upload-mutation-kills.unit.spec.ts:344:3 › AC-7 S-7 boundary and mutation-kill unit tests › AC-7 (d12): UploadError base class sets name to "UploadError" (115ms)
[WebServer] INFO:     127.0.0.1:50324 - "POST /api/test/reset HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:50348 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:50336 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:50342 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:50340 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:50358 - "DELETE /api/uploads/current HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:50362 - "GET /api/users/me HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:50370 - "GET /api/users/me HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:50376 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:50378 - "POST /api/uploads?fileName=one.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:50380 - "GET /api/clips/clip-36/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:50386 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:50398 - "POST /api/uploads?fileName=two.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:53274 - "GET /api/clips/clip-37/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:53276 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:53284 - "POST /api/uploads?fileName=three.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:53288 - "GET /api/clips/clip-38/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:53298 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:53314 - "GET /api/clips/clip-38/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:53326 - "DELETE /api/uploads/current HTTP/1.1" 204 No Content
  ✓  46 [chromium] › tests/unit/upload-mutation-kills.unit.spec.ts:365:3 › AC-7 S-7 boundary and mutation-kill unit tests › AC-7 (d8, d11): getCurrentUser returns a copy and setUnpublishedClip generates strictly increasing clip IDs (447ms)
[WebServer] INFO:     127.0.0.1:53376 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53348 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53360 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53338 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
  ✓  47 [chromium] › tests/unit/upload-mutation-kills.unit.spec.ts:428:3 › AC-7 S-7 boundary and mutation-kill unit tests › AC-7 (d15): formatDuration formats 0, -5, NaN, Infinity as 0:00, 5 as 0:05, and 60 as 1:00 (107ms)
[WebServer] INFO:     127.0.0.1:53388 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53384 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53398 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53392 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
  ✓  48 [chromium] › tests/unit/upload.unit.spec.ts:102:3 › AC-7 S-7 §7 edge cases and §4 uploadAudio unit tests › AC-7 (§7.1, §4): uploadAudio rejects unsupported .ogg format with UnsupportedFormatError (111ms)
[WebServer] INFO:     127.0.0.1:53442 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53412 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53440 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53424 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
  ✓  49 [chromium] › tests/unit/upload.unit.spec.ts:120:3 › AC-7 S-7 §7 edge cases and §4 uploadAudio unit tests › AC-7 (§7.1, d9, §4): uploadAudio rejects audio-only .mp4 extension with UnsupportedFormatError (120ms)
[WebServer] INFO:     127.0.0.1:53486 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53458 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53470 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53450 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
  ✓  50 [chromium] › tests/unit/upload.unit.spec.ts:138:3 › AC-7 S-7 §7 edge cases and §4 uploadAudio unit tests › AC-7 (§7.1, d9, §4): uploadAudio rejects file with no extension with UnsupportedFormatError (109ms)
[WebServer] INFO:     127.0.0.1:53528 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53492 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53502 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53514 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
  ✓  51 [chromium] › tests/unit/upload.unit.spec.ts:156:3 › AC-7 S-7 §7 edge cases and §4 uploadAudio unit tests › AC-7 (§7.1, d9, §4): uploadAudio rejects conflicting MIME type for .wav extension (115ms)
[WebServer] INFO:     127.0.0.1:53556 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53544 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53538 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53566 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
  ✓  52 [chromium] › tests/unit/upload.unit.spec.ts:174:3 › AC-7 S-7 §7 edge cases and §4 uploadAudio unit tests › AC-7 (§7.2, d5, §4): uploadAudio rejects 61 s audio with DurationLimitError (159ms)
[WebServer] INFO:     127.0.0.1:53568 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53608 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53592 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53580 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
  ✓  53 [chromium] › tests/unit/upload.unit.spec.ts:192:3 › AC-7 S-7 §7 edge cases and §4 uploadAudio unit tests › AC-7 (§7.2, d10, §4): uploadAudio rejects 60.04 s audio without rounding (166ms)
[WebServer] INFO:     127.0.0.1:53620 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53612 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53636 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53610 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
  ✓  54 [chromium] › tests/unit/upload.unit.spec.ts:210:3 › AC-7 S-7 §7 edge cases and §4 uploadAudio unit tests › AC-7 (§7.3, d3, d12, §4): uploadAudio rejects corrupted audio with InvalidAudioError (119ms)
[WebServer] INFO:     127.0.0.1:53664 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53650 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53642 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53656 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
  ✓  55 [chromium] › tests/unit/upload.unit.spec.ts:228:3 › AC-7 S-7 §7 edge cases and §4 uploadAudio unit tests › AC-7 (§7.3, d10, §4): uploadAudio rejects 0, NaN, and Infinity durations with InvalidAudioError (122ms)
[WebServer] INFO:     127.0.0.1:53676 - "POST /api/test/reset HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:53698 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53714 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53680 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53684 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53726 - "DELETE /api/uploads/current HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:53740 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53744 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53746 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53752 - "POST /api/uploads?fileName=existing.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:53760 - "GET /api/clips/clip-39/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:53762 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:53776 - "GET /api/clips/clip-39/audio HTTP/1.1" 200 OK
  ✓  56 [chromium] › tests/unit/upload.unit.spec.ts:284:3 › AC-7 S-7 §7 edge cases and §4 uploadAudio unit tests › AC-7 (§7.4, d11): cancelled selection creates no clip when empty and preserves existing clip invariant (262ms)
[WebServer] INFO:     127.0.0.1:53802 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53800 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:53790 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53812 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:53814 - "GET /api/clips/clip-39/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:53830 - "GET /api/clips/clip-39/audio HTTP/1.1" 200 OK
  ✓  57 [chromium] › tests/unit/upload.unit.spec.ts:355:3 › AC-7 S-7 §7 edge cases and §4 uploadAudio unit tests › AC-7 (d13, §4): uploadAudio rejects valid audio when ownershipConfirmed is false (111ms)
[WebServer] INFO:     127.0.0.1:53838 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53842 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:53868 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:53854 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53886 - "GET /api/clips/clip-39/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:53872 - "GET /api/clips/clip-39/audio HTTP/1.1" 200 OK
  ✓  58 [chromium] › tests/unit/upload.unit.spec.ts:374:3 › AC-7 S-7 §7 edge cases and §4 uploadAudio unit tests › AC-7 (d11, §4): uploadAudio rejects file exceeding 20 MB with FileSizeLimitError (115ms)
[WebServer] INFO:     127.0.0.1:53904 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:53902 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53908 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53910 - "GET /api/uploads/current HTTP/1.1" 200 OK
  ✓  59 [chromium] › tests/unit/upload.unit.spec.ts:409:3 › AC-7 S-7 §7 edge cases and §4 uploadAudio unit tests › AC-7 (d12, §4): uploadAudio rejects unreadable file with UploadFailedError (114ms)
[WebServer] INFO:     127.0.0.1:53942 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53966 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53952 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:53968 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:53984 - "GET /api/clips/clip-39/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:53998 - "GET /api/clips/clip-39/audio HTTP/1.1" 200 OK
  ✓  60 [chromium] › tests/unit/upload.unit.spec.ts:454:3 › AC-7 S-7 §7 edge cases and §4 uploadAudio unit tests › AC-7 (§4, d14): uploadAudio accepts valid 5 s WAV and returns unpublished UploadResult (121ms)

  60 passed (39.5s)
[WebServer] [test-backend] ffmpeg version n9.1 Copyright (c) 2000-2026 the FFmpeg developers
[WebServer] [test-backend] ffprobe version n9.1 Copyright (c) 2007-2026 the FFmpeg developers
[WebServer] [test-backend] Python 3.14.10
[WebServer] [test-backend] port 8002, temporary database /tmp/yappify-test-backend-snXkBo/test.db
[WebServer] INFO:     Started server process [3337475]
[WebServer] INFO:     Waiting for application startup.
[WebServer] INFO:     Application startup complete.
[WebServer] INFO:     Uvicorn running on http://127.0.0.1:8002 (Press CTRL+C to quit)
[WebServer] INFO:     127.0.0.1:36932 - "GET /api/health HTTP/1.1" 200 OK
[WebServer] (node:3337490) Warning: The 'NO_COLOR' env is ignored due to the 'FORCE_COLOR' env being set.
[WebServer] (Use `node --trace-warnings ...` to show where the warning was created)

Running 44 tests using 1 worker

(node:3337545) Warning: The 'NO_COLOR' env is ignored due to the 'FORCE_COLOR' env being set.
(Use `node --trace-warnings ...` to show where the warning was created)
[WebServer] INFO:     127.0.0.1:36936 - "POST /api/test/reset HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:36942 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:36958 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:36962 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:36970 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:36976 - "GET /api/users/me HTTP/1.1" 200 OK
  ✓   1 [chromium] › ../tests/characterization/clips.characterization.spec.ts:164:3 › characterization: getCurrentUser() › GU-1 [R] 5b behavior: resolves exactly the mock user { id: 'user-1', displayName: 'Demo User' } (172ms)
[WebServer] INFO:     127.0.0.1:36978 - "POST /api/test/reset HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:37006 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:36992 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:37020 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:36996 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:37022 - "GET /api/users/me HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:37032 - "GET /api/users/me HTTP/1.1" 200 OK
  ✓   2 [chromium] › ../tests/characterization/clips.characterization.spec.ts:175:3 › characterization: getCurrentUser() › GU-2 [R] 5b behavior: repeated calls resolve equal but distinct objects (140ms)
[WebServer] INFO:     127.0.0.1:37046 - "POST /api/test/reset HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:37090 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:37056 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:37062 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:37076 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:37096 - "GET /api/users/me HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:37112 - "GET /api/users/me HTTP/1.1" 200 OK
  ✓   3 [chromium] › ../tests/characterization/clips.characterization.spec.ts:185:3 › characterization: getCurrentUser() › GU-3 [R] 5b behavior: resolved copy is mutable and mutating it does not affect later calls (139ms)
[WebServer] INFO:     127.0.0.1:37126 - "POST /api/test/reset HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:37166 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:37154 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:37138 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:37182 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:37194 - "GET /api/users/me HTTP/1.1" 200 OK
  ✓   4 [chromium] › ../tests/characterization/clips.characterization.spec.ts:201:3 › characterization: getCurrentUser() › GU-4 [R] 5b behavior: extra runtime arguments are ignored (134ms)
[WebServer] INFO:     127.0.0.1:37198 - "POST /api/test/reset HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:37228 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:37230 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:37202 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:37212 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:37232 - "GET /api/users/me HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:37238 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:37252 - "POST /api/uploads?fileName=tone.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:37258 - "GET /api/clips/clip-1/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:37262 - "GET /api/users/me HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:37278 - "DELETE /api/uploads/current HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:37294 - "GET /api/users/me HTTP/1.1" 200 OK
  ✓   5 [chromium] › ../tests/characterization/clips.characterization.spec.ts:206:3 › characterization: getCurrentUser() › GU-5 [R] 5b behavior: result is independent of empty, populated, and removed store states (245ms)
[WebServer] INFO:     127.0.0.1:37306 - "POST /api/test/reset HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:37330 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:37328 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:37320 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:37338 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:37350 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:37354 - "POST /api/uploads?fileName=tone.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:37356 - "GET /api/clips/clip-2/audio HTTP/1.1" 200 OK
  ✓   6 [chromium] › ../tests/characterization/clips.characterization.spec.ts:228:3 › characterization: setUnpublishedClip() normal input › SU-1 [C] 5b behavior: valid 5 s WAV resolves 7 keys with a server id, owner, file name, measured duration and stored Blob (232ms)
[WebServer] INFO:     127.0.0.1:37362 - "POST /api/test/reset HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:37388 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:37368 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:37378 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:37374 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:37404 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:37414 - "POST /api/uploads?fileName=tone.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:37424 - "GET /api/clips/clip-3/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:37428 - "GET /api/users/me HTTP/1.1" 200 OK
  ✓   7 [chromium] › ../tests/characterization/clips.characterization.spec.ts:254:3 › characterization: setUnpublishedClip() normal input › SU-2 [R] 5b behavior: ownerId equals getCurrentUser().id (232ms)
[WebServer] INFO:     127.0.0.1:37444 - "POST /api/test/reset HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:37452 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:37480 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:37470 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:37464 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:37484 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:37500 - "POST /api/uploads?fileName=a.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:37508 - "GET /api/clips/clip-4/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:37518 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:37532 - "POST /api/uploads?fileName=b.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:37544 - "GET /api/clips/clip-5/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:37548 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:37552 - "POST /api/uploads?fileName=c.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:37568 - "GET /api/clips/clip-6/audio HTTP/1.1" 200 OK
  ✓   8 [chromium] › ../tests/characterization/clips.characterization.spec.ts:263:3 › characterization: setUnpublishedClip() normal input › SU-3 [C] 5b behavior: successive uploads get distinct, strictly increasing server ids (444ms)
[WebServer] INFO:     127.0.0.1:37570 - "POST /api/test/reset HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:37604 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:37580 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:37594 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:37578 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:37618 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:37634 - "POST /api/uploads?fileName=first.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:37636 - "GET /api/clips/clip-7/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:37640 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:37644 - "POST /api/uploads?fileName=second.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:37648 - "GET /api/clips/clip-8/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:37664 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:37674 - "GET /api/clips/clip-8/audio HTTP/1.1" 200 OK
  ✓   9 [chromium] › ../tests/characterization/clips.characterization.spec.ts:275:3 › characterization: setUnpublishedClip() normal input › SU-4 [R+C] 5b behavior: a second upload replaces the stored clip (matched by id, name and bytes) (353ms)
[WebServer] INFO:     127.0.0.1:37680 - "POST /api/test/reset HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:37694 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:37718 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:37708 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:37696 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:37726 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:37738 - "POST /api/uploads?fileName=orig.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:37740 - "GET /api/clips/clip-9/audio HTTP/1.1" 200 OK
  ✓  10 [chromium] › ../tests/characterization/clips.characterization.spec.ts:304:3 › characterization: setUnpublishedClip() normal input › SU-5 [C] 5b behavior: audio is a new Blob holding exactly the original bytes (AM-07) (242ms)
[WebServer] INFO:     127.0.0.1:37756 - "POST /api/test/reset HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:37788 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:37774 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:37780 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:37762 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:37804 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:37810 - "POST /api/uploads?fileName=tone.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:37818 - "GET /api/clips/clip-10/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:37820 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:37828 - "GET /api/clips/clip-10/audio HTTP/1.1" 200 OK
  ✓  11 [chromium] › ../tests/characterization/clips.characterization.spec.ts:322:3 › characterization: setUnpublishedClip() normal input › SU-6 [C/I] 5b behavior: resolves a new object; input not mutated; metadata equals a later read, as a separate object (248ms)
[WebServer] INFO:     127.0.0.1:37842 - "POST /api/test/reset HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:37876 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:37882 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:37850 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:37860 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:37886 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:37888 - "POST /api/uploads?fileName=tone.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:37904 - "GET /api/clips/clip-11/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:37914 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:37918 - "GET /api/clips/clip-11/audio HTTP/1.1" 200 OK
  ✓  12 [chromium] › ../tests/characterization/clips.characterization.spec.ts:348:3 › characterization: setUnpublishedClip() normal input › SU-7 [R+C] 5b behavior: later input mutation does not change the stored clip; audio is not shared (253ms)
[WebServer] INFO:     127.0.0.1:37920 - "POST /api/test/reset HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:37924 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:37940 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:37960 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:37952 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:37968 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:37974 - "POST /api/uploads?fileName=seed.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:37986 - "GET /api/clips/clip-12/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:37990 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:38002 - "GET /api/clips/clip-12/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:38006 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:38016 - "POST /api/uploads?fileName=&ownershipConfirmed=true HTTP/1.1" 422 Unprocessable Content
[WebServer] INFO:     127.0.0.1:38030 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:38042 - "GET /api/clips/clip-12/audio HTTP/1.1" 200 OK
  ✓  13 [chromium] › ../tests/characterization/clips.characterization.spec.ts:378:3 › characterization: setUnpublishedClip() empty data › SU-8 [B] 5b behavior: empty fileName '' is rejected (422 VALIDATION_ERROR -> UploadFailedError); stored clip unchanged (252ms)
[WebServer] INFO:     127.0.0.1:38044 - "POST /api/test/reset HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:38074 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:38066 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:38060 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:38056 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:38088 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:38092 - "POST /api/uploads?fileName=seed.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:38104 - "GET /api/clips/clip-13/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:38112 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:38122 - "GET /api/clips/clip-13/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:38138 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:38150 - "POST /api/uploads?fileName=empty.wav&ownershipConfirmed=true HTTP/1.1" 400 Bad Request
[WebServer] INFO:     127.0.0.1:38162 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:38178 - "POST /api/uploads?fileName=tone.wav&ownershipConfirmed=true HTTP/1.1" 400 Bad Request
[WebServer] INFO:     127.0.0.1:38192 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:38198 - "GET /api/clips/clip-13/audio HTTP/1.1" 200 OK
  ✓  14 [chromium] › ../tests/characterization/clips.characterization.spec.ts:395:3 › characterization: setUnpublishedClip() empty data › SU-9 [B] 5b behavior: zero-byte File and zero-byte Blob (declared audio/wav) are rejected as empty (400); stored clip unchanged (254ms)
[WebServer] INFO:     127.0.0.1:38210 - "POST /api/test/reset HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:38230 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:38244 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:38218 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:38216 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:38258 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:38260 - "POST /api/uploads?fileName=claimed.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:38262 - "GET /api/clips/clip-14/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:38264 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:38274 - "POST /api/uploads?fileName=claimed.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:38288 - "GET /api/clips/clip-15/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:38294 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:38298 - "POST /api/uploads?fileName=claimed.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:38312 - "GET /api/clips/clip-16/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:38314 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:38330 - "POST /api/uploads?fileName=claimed.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:38346 - "GET /api/clips/clip-17/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:38350 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:38358 - "POST /api/uploads?fileName=claimed.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:38370 - "GET /api/clips/clip-18/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:38372 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:38382 - "POST /api/uploads?fileName=claimed.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:38398 - "GET /api/clips/clip-19/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:38412 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:38426 - "GET /api/clips/clip-19/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:38432 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:38446 - "POST /api/uploads?fileName=long.wav&ownershipConfirmed=true HTTP/1.1" 422 Unprocessable Content
[WebServer] INFO:     127.0.0.1:38462 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:38478 - "GET /api/clips/clip-19/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:38486 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:38500 - "POST /api/uploads?fileName=edge.wav&ownershipConfirmed=true HTTP/1.1" 422 Unprocessable Content
[WebServer] INFO:     127.0.0.1:38504 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:38520 - "GET /api/clips/clip-19/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:38524 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:38528 - "POST /api/uploads?fileName=sixty.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:38536 - "GET /api/clips/clip-20/audio HTTP/1.1" 200 OK
  ✓  15 [chromium] › ../tests/characterization/clips.characterization.spec.ts:418:3 › characterization: setUnpublishedClip() invalid / malformed input (validated in 5b) › SU-10 [C+B] 5b behavior: claimed durations are ignored (server measures 5 s); real 61 s and 60.04 s are rejected, 60.00 s accepted (1.3s)
[WebServer] INFO:     127.0.0.1:38550 - "POST /api/test/reset HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:38552 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:38580 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:38568 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:38562 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:38590 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:38594 - "POST /api/uploads?fileName=claimed.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:38596 - "GET /api/clips/clip-21/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:38606 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:38612 - "POST /api/uploads?fileName=claimed.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:38624 - "GET /api/clips/clip-22/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:38626 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:38628 - "POST /api/uploads?fileName=claimed.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:38640 - "GET /api/clips/clip-23/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:38656 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:38666 - "GET /api/clips/clip-23/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:38668 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:38678 - "POST /api/uploads?fileName=clip.mp4&ownershipConfirmed=true HTTP/1.1" 415 Unsupported Media Type
[WebServer] INFO:     127.0.0.1:38692 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:38704 - "POST /api/uploads?fileName=tone.wav&ownershipConfirmed=true HTTP/1.1" 415 Unsupported Media Type
[WebServer] INFO:     127.0.0.1:38712 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:38726 - "GET /api/clips/clip-23/audio HTTP/1.1" 200 OK
  ✓  16 [chromium] › ../tests/characterization/clips.characterization.spec.ts:454:3 › characterization: setUnpublishedClip() invalid / malformed input (validated in 5b) › SU-11 [C+B] 5b behavior: claimed MIME types are ignored (stored audio/wav); unsupported declared formats are rejected (488ms)
[WebServer] INFO:     127.0.0.1:38738 - "POST /api/test/reset HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:38782 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:38766 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:38746 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:38758 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:38798 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:38814 - "POST /api/uploads?fileName=a.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:53210 - "GET /api/clips/clip-24/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:53218 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:53230 - "POST /api/uploads?fileName=b.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:53238 - "GET /api/clips/clip-25/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:53252 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:53266 - "GET /api/clips/clip-25/audio HTTP/1.1" 200 OK
  ✓  17 [chromium] › ../tests/characterization/clips.characterization.spec.ts:479:3 › characterization: setUnpublishedClip() invalid / malformed input (validated in 5b) › SU-12 [B] 5b behavior: a missing or 'published' status is never stored; clips are always unpublished (342ms)
[WebServer] INFO:     127.0.0.1:53274 - "POST /api/test/reset HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:53284 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53312 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53298 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53286 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53316 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53330 - "POST /api/uploads?fileName=renamed.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:53336 - "GET /api/clips/clip-26/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:53344 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:53354 - "POST /api/uploads?fileName=sub%2Fdir%2Fclip.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:53368 - "GET /api/clips/clip-27/audio HTTP/1.1" 200 OK
  ✓  18 [chromium] › ../tests/characterization/clips.characterization.spec.ts:492:3 › characterization: setUnpublishedClip() invalid / malformed input (validated in 5b) › SU-13 [R] 5b behavior: the fileName argument is stored even when it differs from audio.name; path components are stripped (329ms)
[WebServer] INFO:     127.0.0.1:53376 - "POST /api/test/reset HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:53414 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53390 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53406 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53412 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53426 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53430 - "POST /api/uploads?fileName=outer.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:53434 - "GET /api/clips/clip-28/audio HTTP/1.1" 200 OK
  ✓  19 [chromium] › ../tests/characterization/clips.characterization.spec.ts:502:3 › characterization: setUnpublishedClip() invalid / malformed input (validated in 5b) › SU-14 [R] 5b behavior: id/ownerId/fileName supplied inside result are ignored; the server assigns them (228ms)
[WebServer] INFO:     127.0.0.1:53444 - "POST /api/test/reset HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:53464 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53452 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53484 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53476 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53494 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53510 - "POST /api/uploads?fileName=tone.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:53522 - "GET /api/clips/clip-29/audio HTTP/1.1" 200 OK
  ✓  20 [chromium] › ../tests/characterization/clips.characterization.spec.ts:518:3 › characterization: setUnpublishedClip() invalid / malformed input (validated in 5b) › SU-15 [B] 5b behavior: unknown extra properties on result are not copied into the clip (231ms)
[WebServer] INFO:     127.0.0.1:53538 - "POST /api/test/reset HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:53562 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53550 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53556 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53566 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53580 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53588 - "POST /api/uploads?fileName=seed.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:53596 - "GET /api/clips/clip-30/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:53612 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:53614 - "GET /api/clips/clip-30/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:53626 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:53634 - "GET /api/clips/clip-30/audio HTTP/1.1" 200 OK
  ✓  21 [chromium] › ../tests/characterization/clips.characterization.spec.ts:525:3 › characterization: setUnpublishedClip() invalid / malformed input (validated in 5b) › SU-16 [B] 5b behavior: non-string fileName (42, null, undefined, omitted) is rejected before any request; stored clip unchanged (256ms)
[WebServer] INFO:     127.0.0.1:53646 - "POST /api/test/reset HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:53688 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53696 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53660 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53674 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53698 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53714 - "POST /api/uploads?fileName=seed.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:53730 - "GET /api/clips/clip-31/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:53736 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:53750 - "GET /api/clips/clip-31/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:53762 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:53764 - "GET /api/clips/clip-31/audio HTTP/1.1" 200 OK
  ✓  22 [chromium] › ../tests/characterization/clips.characterization.spec.ts:549:3 › characterization: setUnpublishedClip() invalid / malformed input (validated in 5b) › SU-17 [B] 5b behavior: null, undefined or missing result is rejected before any request; no clip without audio is stored (245ms)
[WebServer] INFO:     127.0.0.1:53770 - "POST /api/test/reset HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:53780 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53790 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53800 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53802 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53808 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53818 - "POST /api/uploads?fileName=seed.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:53834 - "GET /api/clips/clip-32/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:53844 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:53860 - "GET /api/clips/clip-32/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:53870 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:53878 - "GET /api/clips/clip-32/audio HTTP/1.1" 200 OK
  ✓  23 [chromium] › ../tests/characterization/clips.characterization.spec.ts:572:3 › characterization: setUnpublishedClip() invalid / malformed input (validated in 5b) › SU-18 [B] 5b behavior: string or number result is rejected before any request; no indexed keys are stored (244ms)
[WebServer] INFO:     127.0.0.1:53882 - "POST /api/test/reset HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:53900 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53906 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53898 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53888 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53918 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:53934 - "POST /api/uploads?fileName=first.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:53942 - "GET /api/clips/clip-33/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:53944 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:53946 - "POST /api/uploads?fileName=&ownershipConfirmed=true HTTP/1.1" 422 Unprocessable Content
[WebServer] INFO:     127.0.0.1:53962 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:53970 - "POST /api/uploads?fileName=bad.wav&ownershipConfirmed=true HTTP/1.1" 422 Unprocessable Content
[WebServer] INFO:     127.0.0.1:53980 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:53994 - "GET /api/clips/clip-33/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:54002 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:54006 - "POST /api/uploads?fileName=second.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:54016 - "GET /api/clips/clip-34/audio HTTP/1.1" 200 OK
  ✓  24 [chromium] › ../tests/characterization/clips.characterization.spec.ts:594:3 › characterization: setUnpublishedClip() invalid / malformed input (validated in 5b) › SU-19 [I] 5b behavior: malformed calls store nothing; the next valid upload still gets a greater id (405ms)
[WebServer] INFO:     127.0.0.1:54024 - "POST /api/test/reset HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:54066 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:54040 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:54056 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:54046 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:54080 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
  ✓  25 [chromium] › ../tests/characterization/clips.characterization.spec.ts:627:3 › characterization: getUnpublishedClip() › GG-1 [R] 5b behavior: resolves null for an empty store (121ms)
[WebServer] INFO:     127.0.0.1:54094 - "POST /api/test/reset HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:54138 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:54098 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:54126 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:54114 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:54152 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:54162 - "POST /api/uploads?fileName=tone.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:54164 - "GET /api/clips/clip-35/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:54178 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:54186 - "GET /api/clips/clip-35/audio HTTP/1.1" 200 OK
  ✓  26 [chromium] › ../tests/characterization/clips.characterization.spec.ts:631:3 › characterization: getUnpublishedClip() › GG-2 [C] 5b behavior: resolves the stored clip (equal metadata, identical bytes) as a new object (230ms)
[WebServer] INFO:     127.0.0.1:54196 - "POST /api/test/reset HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:54228 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:54216 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:54206 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:54222 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:54236 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:54238 - "POST /api/uploads?fileName=first.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:54250 - "GET /api/clips/clip-36/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:54254 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:54266 - "POST /api/uploads?fileName=second.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:54280 - "GET /api/clips/clip-37/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:54292 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:54298 - "GET /api/clips/clip-37/audio HTTP/1.1" 200 OK
  ✓  27 [chromium] › ../tests/characterization/clips.characterization.spec.ts:647:3 › characterization: getUnpublishedClip() › GG-3 [R] 5b behavior: resolves the replacement clip after another upload (340ms)
[WebServer] INFO:     127.0.0.1:54304 - "POST /api/test/reset HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:54336 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:54332 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:54324 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:54312 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:54342 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:54348 - "POST /api/uploads?fileName=tone.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:54356 - "GET /api/clips/clip-38/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:54368 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:54378 - "GET /api/clips/clip-38/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:54392 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:54406 - "GET /api/clips/clip-38/audio HTTP/1.1" 200 OK
  ✓  28 [chromium] › ../tests/characterization/clips.characterization.spec.ts:662:3 › characterization: getUnpublishedClip() › GG-4 [C] 5b behavior: repeated calls resolve equal but distinct objects (240ms)
[WebServer] INFO:     127.0.0.1:54418 - "POST /api/test/reset HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:54460 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:54454 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:54430 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:54438 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:54472 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:54480 - "POST /api/uploads?fileName=tone.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:54482 - "GET /api/clips/clip-39/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:54498 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:54506 - "GET /api/clips/clip-39/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:54508 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:54512 - "GET /api/clips/clip-39/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:54522 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:54532 - "GET /api/clips/clip-39/audio HTTP/1.1" 200 OK
  ✓  29 [chromium] › ../tests/characterization/clips.characterization.spec.ts:677:3 › characterization: getUnpublishedClip() › GG-5 [B] 5b behavior: mutating a resolved clip (ownerId, status, fileName, duration) does not change the stored clip (249ms)
[WebServer] INFO:     127.0.0.1:54538 - "POST /api/test/reset HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:54544 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:54560 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:54572 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:54550 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:54576 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:54582 - "POST /api/uploads?fileName=tone.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:54592 - "GET /api/clips/clip-40/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:54594 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:54610 - "GET /api/clips/clip-40/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:54620 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:54636 - "GET /api/clips/clip-40/audio HTTP/1.1" 200 OK
  ✓  30 [chromium] › ../tests/characterization/clips.characterization.spec.ts:695:3 › characterization: getUnpublishedClip() › GG-6 [R] 5b behavior: extra runtime arguments are ignored (234ms)
[WebServer] INFO:     127.0.0.1:54644 - "POST /api/test/reset HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:54668 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:54654 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:54686 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:54678 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:54692 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:54702 - "POST /api/uploads?fileName=tone.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:54706 - "GET /api/clips/clip-41/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:54710 - "DELETE /api/uploads/current HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:54714 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
  ✓  31 [chromium] › ../tests/characterization/clips.characterization.spec.ts:705:3 › characterization: getUnpublishedClip() › GG-7 [R] 5b behavior: resolves null again after removal (235ms)
[WebServer] INFO:     127.0.0.1:54716 - "POST /api/test/reset HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:54738 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:54726 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:54734 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:54724 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:54740 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:54756 - "POST /api/uploads?fileName=tone.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:54760 - "GET /api/clips/clip-42/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:54766 - "DELETE /api/uploads/current HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:54780 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
  ✓  32 [chromium] › ../tests/characterization/clips.characterization.spec.ts:719:3 › characterization: removeUnpublishedClip() › RM-1 [R] 5b behavior: removes an existing clip and resolves undefined (231ms)
[WebServer] INFO:     127.0.0.1:54790 - "POST /api/test/reset HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:54828 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:54810 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:54820 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:54806 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:54834 - "DELETE /api/uploads/current HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:54844 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
  ✓  33 [chromium] › ../tests/characterization/clips.characterization.spec.ts:728:3 › characterization: removeUnpublishedClip() › RM-2 [R] 5b behavior: removing from an empty store resolves and leaves null (126ms)
[WebServer] INFO:     127.0.0.1:54846 - "POST /api/test/reset HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:54864 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:54848 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:54868 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:54874 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:54880 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:54892 - "POST /api/uploads?fileName=tone.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:54894 - "GET /api/clips/clip-43/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:54910 - "DELETE /api/uploads/current HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:54926 - "DELETE /api/uploads/current HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:54934 - "DELETE /api/uploads/current HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:54950 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
  ✓  34 [chromium] › ../tests/characterization/clips.characterization.spec.ts:736:3 › characterization: removeUnpublishedClip() › RM-3 [R] 5b behavior: repeated removal resolves and stays null (243ms)
[WebServer] INFO:     127.0.0.1:54954 - "POST /api/test/reset HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:54974 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:54960 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:54958 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:54978 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:54992 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:54996 - "POST /api/uploads?fileName=a.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:55008 - "GET /api/clips/clip-44/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:55010 - "DELETE /api/uploads/current HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:55014 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55018 - "POST /api/uploads?fileName=b.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:55020 - "GET /api/clips/clip-45/audio HTTP/1.1" 200 OK
  ✓  35 [chromium] › ../tests/characterization/clips.characterization.spec.ts:749:3 › characterization: removeUnpublishedClip() › RM-4 [R+C] 5b behavior: the id sequence is not reset by removal (upload, remove, upload gives a greater id) (336ms)
[WebServer] INFO:     127.0.0.1:55034 - "POST /api/test/reset HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:55036 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55046 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55064 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55052 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55068 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55080 - "POST /api/uploads?fileName=held.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:55082 - "GET /api/clips/clip-46/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:55086 - "DELETE /api/uploads/current HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:55088 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
  ✓  36 [chromium] › ../tests/characterization/clips.characterization.spec.ts:763:3 › characterization: removeUnpublishedClip() › RM-5 [R] 5b behavior: a previously held clip keeps its data and readable audio after removal (235ms)
[WebServer] INFO:     127.0.0.1:55100 - "POST /api/test/reset HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:55126 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55114 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55140 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55124 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55142 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55148 - "POST /api/uploads?fileName=tone.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:55150 - "GET /api/clips/clip-47/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:55152 - "DELETE /api/uploads/current HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:55168 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
  ✓  37 [chromium] › ../tests/characterization/clips.characterization.spec.ts:780:3 › characterization: removeUnpublishedClip() › RM-6 [R] 5b behavior: extra runtime arguments are ignored (store is still cleared) (231ms)
[WebServer] INFO:     127.0.0.1:55178 - "POST /api/test/reset HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:55220 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55214 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55200 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55186 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55236 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55248 - "POST /api/uploads?fileName=persist.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:55264 - "GET /api/clips/clip-48/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:55274 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:55290 - "GET /api/clips/clip-48/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:55294 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55320 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55304 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:55324 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:55330 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:55358 - "GET /api/clips/clip-48/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:55342 - "GET /api/clips/clip-48/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:55374 - "GET /api/clips/clip-48/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:55386 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:55398 - "POST /api/uploads?fileName=next.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:55402 - "GET /api/clips/clip-49/audio HTTP/1.1" 200 OK
  ✓  38 [chromium] › ../tests/characterization/clips.characterization.spec.ts:794:3 › characterization: page lifetime › PL-1 [C] 5b behavior: a page reload keeps the stored clip (same id, name, duration, bytes); ids keep increasing (398ms)
[WebServer] INFO:     127.0.0.1:55408 - "POST /api/test/reset HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:55424 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55442 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55426 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55434 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55456 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55462 - "POST /api/uploads?fileName=seed.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:55472 - "GET /api/clips/clip-50/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:55488 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:55502 - "GET /api/clips/clip-50/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:55516 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:55524 - "POST /api/uploads?fileName=tone.wav&ownershipConfirmed=false HTTP/1.1" 422 Unprocessable Content
[WebServer] INFO:     127.0.0.1:55536 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:55550 - "GET /api/clips/clip-50/audio HTTP/1.1" 200 OK
  ✓  39 [chromium] › ../tests/characterization/clips.characterization.spec.ts:818:3 › characterization: 5b additions › CR-1 5b behavior: ownershipConfirmed false is rejected (OwnershipNotConfirmedError); stored clip unchanged (248ms)
[WebServer] INFO:     127.0.0.1:55558 - "POST /api/test/reset HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:55572 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55580 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55570 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55586 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55596 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55602 - "POST /api/uploads?fileName=seed.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:55618 - "GET /api/clips/clip-51/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:55628 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:55640 - "GET /api/clips/clip-51/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:55642 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:55658 - "POST /api/uploads?fileName=corrupt.wav&ownershipConfirmed=true HTTP/1.1" 422 Unprocessable Content
[WebServer] INFO:     127.0.0.1:55670 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:55686 - "GET /api/clips/clip-51/audio HTTP/1.1" 200 OK
  ✓  40 [chromium] › ../tests/characterization/clips.characterization.spec.ts:832:3 › characterization: 5b additions › CR-2 5b behavior: undecodable bytes named .wav are rejected (InvalidAudioError); stored clip unchanged (304ms)
[WebServer] INFO:     127.0.0.1:55692 - "POST /api/test/reset HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:55710 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55696 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55718 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55712 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55724 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55734 - "POST /api/recordings HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:55736 - "GET /api/recordings/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:55752 - "GET /api/clips/clip-52/audio HTTP/1.1" 200 OK
  ✓  41 [chromium] › ../tests/characterization/clips.characterization.spec.ts:847:3 › characterization: 5b additions › CR-3 5b behavior: saveRecordingClip stores the bytes with a content-derived MIME and server duration (229ms)
[WebServer] INFO:     127.0.0.1:55762 - "POST /api/test/reset HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:55764 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55774 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55782 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55796 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55812 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55820 - "POST /api/uploads?fileName=up.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:55826 - "GET /api/clips/clip-53/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:55834 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55850 - "POST /api/recordings HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:55858 - "GET /api/uploads/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:55864 - "GET /api/clips/clip-53/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:55870 - "GET /api/recordings/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:55878 - "GET /api/clips/clip-54/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:55890 - "DELETE /api/uploads/current HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:55900 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55912 - "GET /api/recordings/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:55926 - "GET /api/clips/clip-54/audio HTTP/1.1" 200 OK
  ✓  42 [chromium] › ../tests/characterization/clips.characterization.spec.ts:875:3 › characterization: 5b additions › CR-4 5b behavior: a recording and an upload coexist; removing the upload keeps the recording (354ms)
[WebServer] INFO:     127.0.0.1:55930 - "POST /api/test/reset HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:55934 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55944 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55932 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55946 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55952 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:55964 - "POST /api/recordings HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:55978 - "GET /api/recordings/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:55980 - "POST /api/recordings HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:55986 - "GET /api/recordings/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:55990 - "GET /api/clips/clip-56/audio HTTP/1.1" 200 OK
  ✓  43 [chromium] › ../tests/characterization/clips.characterization.spec.ts:903:3 › characterization: 5b additions › CR-5 5b behavior: queued recording saves are serialized; a superseded save is never sent; the latest is stored (330ms)
[WebServer] INFO:     127.0.0.1:56004 - "POST /api/test/reset HTTP/1.1" 204 No Content
[WebServer] INFO:     127.0.0.1:56020 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:56034 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:56018 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:56036 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:56048 - "GET /api/recordings/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:56056 - "POST /api/recordings HTTP/1.1" 201 Created
[WebServer] INFO:     127.0.0.1:56086 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:56068 - "GET /api/recordings/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:56072 - "GET /api/uploads/current HTTP/1.1" 404 Not Found
[WebServer] INFO:     127.0.0.1:56078 - "GET /api/recordings/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:56092 - "GET /api/recordings/current HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:56106 - "GET /api/clips/clip-57/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:56122 - "GET /api/clips/clip-57/audio HTTP/1.1" 200 OK
[WebServer] INFO:     127.0.0.1:56124 - "GET /api/clips/clip-57/audio HTTP/1.1" 200 OK
  ✓  44 [chromium] › ../tests/characterization/clips.characterization.spec.ts:926:3 › characterization: 5b additions › CR-6 5b behavior: a saved recording survives a page reload with identical bytes (274ms)

  44 passed (14.7s)
ALL SUITES GREEN
EXIT:0

$ make run   # in the background; then the commands below
./scripts/run.sh

> dev
> vite


  VITE v8.3.7  ready in 105 ms

  ➜  Local:   http://localhost:5173/
  ➜  Network: use --host to expose
INFO:     Started server process [3340243]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
INFO:     127.0.0.1:53298 - "GET /api/health HTTP/1.1" 200 OK
INFO:     127.0.0.1:53302 - "GET /api/health HTTP/1.1" 200 OK
INFO:     127.0.0.1:53314 - "POST /api/uploads?fileName=demo.wav&ownershipConfirmed=true HTTP/1.1" 201 Created
make: *** [Makefile:6: run] Error 143
INFO:     Shutting down
INFO:     Waiting for application shutdown.
INFO:     Application shutdown complete.
INFO:     Finished server process [3340243]

$ curl -s http://127.0.0.1:8000/api/health
{"status":"ok"}
$ curl -s -o /dev/null -w "%{http_code}" http://localhost:5173/
200

$ make demo
./scripts/demo.sh
{"id":"clip-1","ownerId":"user-1","status":"unpublished","audioUrl":"/api/clips/clip-1/audio","createdAt":"2026-12-08T18:53:02.784532Z","source":"upload","mimeType":"audio/wav","fileName":"demo.wav","durationSeconds":2.0,"byteSize":32044}
demo exit:0
```

## Anything fixed after this run

No fixes were needed; every README command above exited 0.
