"""Seeded demo content: a hardcoded service account and its published clip.

The service account publishes one real clip through the normal `clips` table, so
logged-out visitors see a playable example in the same feed, with the same card,
like button and player as every other clip. See docs/backend-design.md §11.

The audio is synthesized here with the stdlib: a deterministic two-syllable formant
burst (the frontend originally shipped the same waveform as a base64 asset). Keeping
the generator server-side means the clip, its duration and its SHA-256 always agree.
"""

from __future__ import annotations

import hashlib
import math
import sqlite3
import struct
import wave
from contextlib import closing
from io import BytesIO
from pathlib import Path
from typing import Callable

from app.config import MOCK_USER_ID, SERVICE_USER_ID
from app.db import connect

SERVICE_USERNAME = "yappify"
SERVICE_DISPLAY_NAME = "Yappify"
DEMO_CLIP_TITLE = "oof"
DEMO_CLIP_DESCRIPTION = "The first sound on Yappify. #oof"
DEMO_CLIP_FILENAME = "oof.wav"
DEMO_CLIP_MIME = "audio/wav"
DEMO_CREATED_AT = "2026-12-06T00:00:00Z"

_SAMPLE_RATE = 22_050


def _syllable(
    count: int,
    f0_start: float,
    f0_end: float,
    formant_one: float,
    formant_two: float,
    decay: float,
    noise: Callable[[], float],
) -> list[float]:
    """Return one decaying syllable: buzzy source through two formant resonators."""
    source: list[float] = []
    phase = 0.0
    for index in range(count):
        t = index / count
        phase += (f0_start + (f0_end - f0_start) * (t**0.7)) / _SAMPLE_RATE
        source.append(
            math.exp(-((phase % 1.0) * 22.0)) + noise() * 0.05
        )

    low = _resonate(source, formant_one, 90.0)
    high = _resonate(source, formant_two, 130.0)
    attack = max(1, int(_SAMPLE_RATE * 0.008))
    return [
        (low[i] + 0.45 * high[i])
        * min(1.0, i / attack)
        * math.exp(-decay * (i / count))
        for i in range(count)
    ]


def _resonate(samples: list[float], frequency: float, bandwidth: float) -> list[float]:
    """Two-pole resonator for the synthesized formant burst."""
    radius = math.exp((-math.pi * bandwidth) / _SAMPLE_RATE)
    coefficient = 2.0 * radius * math.cos((2.0 * math.pi * frequency) / _SAMPLE_RATE)
    out: list[float] = []
    previous = 0.0
    before_previous = 0.0
    for sample in samples:
        value = sample + coefficient * previous - radius * radius * before_previous
        before_previous = previous
        previous = value
        out.append(value)
    return out


def _noise_generator() -> Callable[[], float]:
    """Return a deterministic noise source in [-1, 1) from the seeded 32-bit LCG."""
    state = 11

    def sample() -> float:
        nonlocal state
        state = (state * 1_103_515_245 + 12_345) & 0x7FFFFFFF
        return (state / 0x7FFFFFFF) * 2.0 - 1.0

    return sample


def synthesize_demo_wav() -> bytes:
    """Return the demo clip as a mono 16-bit PCM WAV (~1.10 s, ~48 KiB)."""
    noise = _noise_generator()
    first = _syllable(int(_SAMPLE_RATE * 0.62), 195.0, 120.0, 640.0, 1150.0, 1.6, noise)
    gap = [0.0] * int(_SAMPLE_RATE * 0.04)
    second = _syllable(int(_SAMPLE_RATE * 0.44), 150.0, 90.0, 520.0, 980.0, 2.2, noise)
    samples = first + gap + second

    peak = max((abs(sample) for sample in samples), default=0.0) or 1.0
    pcm = struct.pack(
        f"<{len(samples)}h",
        *(max(-32768, min(32767, round((0.95 * 32767 * sample) / peak))) for sample in samples),
    )

    buf = BytesIO()
    with wave.open(buf, "wb") as writer:
        writer.setnchannels(1)
        writer.setsampwidth(2)
        writer.setframerate(_SAMPLE_RATE)
        writer.writeframes(pcm)
    return buf.getvalue()


def ensure_demo_content(db_path: Path) -> None:
    """Create the service account, its demo clip, and one like; idempotent."""
    audio = synthesize_demo_wav()
    digest = hashlib.sha256(audio).hexdigest()
    seconds = round((len(audio) - 44) / 2 / _SAMPLE_RATE, 3)

    with closing(connect(db_path)) as conn:
        conn.execute("BEGIN IMMEDIATE;")
        row = conn.execute(
            "SELECT id FROM users WHERE username = ?", (SERVICE_USERNAME,)
        ).fetchone()
        if row is None:
            conn.execute(
                """
                INSERT INTO users (id, username, display_name, created_at, last_login_at)
                VALUES (?, ?, ?, ?, NULL)
                """,
                (SERVICE_USER_ID, SERVICE_USERNAME, SERVICE_DISPLAY_NAME, DEMO_CREATED_AT),
            )
            owner_id = SERVICE_USER_ID
        else:
            owner_id = str(row["id"])

        clip_row = conn.execute(
            """
            SELECT id FROM clips
            WHERE owner_id = ? AND source = 'clip' AND title = ?
            ORDER BY id
            LIMIT 1
            """,
            (owner_id, DEMO_CLIP_TITLE),
        ).fetchone()
        if clip_row is None:
            cursor = conn.execute(
                """
                INSERT INTO clips (
                    owner_id, source, status, title, description, transcript,
                    mime_type, original_filename, duration_seconds, byte_size,
                    sha256, audio, created_at
                ) VALUES (?, 'clip', 'published', ?, ?, NULL, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    owner_id,
                    DEMO_CLIP_TITLE,
                    DEMO_CLIP_DESCRIPTION,
                    DEMO_CLIP_MIME,
                    DEMO_CLIP_FILENAME,
                    seconds,
                    len(audio),
                    digest,
                    audio,
                    DEMO_CREATED_AT,
                ),
            )
            clip_id = int(cursor.lastrowid)
        else:
            clip_id = int(clip_row["id"])

        # The fixture contains no speech, and the schema models that as a first-class state:
        # a completed job with `no_speech = 1`, empty text and no detected language. Seeding the
        # row also stops `backfill_transcriptions` from queueing the fixture on every start.
        conn.execute(
            """
            INSERT OR IGNORE INTO transcriptions (
                clip_id, audio_sha256, status, claim_token, text, no_speech, language,
                language_probability, model, error_code, attempts, created_at, updated_at,
                started_at, completed_at
            ) VALUES (?, ?, 'completed', NULL, '', 1, NULL, NULL, 'fixture', NULL, 1, ?, ?, ?, ?)
            """,
            (clip_id, digest, DEMO_CREATED_AT, DEMO_CREATED_AT, DEMO_CREATED_AT, DEMO_CREATED_AT),
        )
        conn.execute(
            """
            INSERT OR IGNORE INTO likes (user_id, clip_id, created_at)
            VALUES (?, ?, ?)
            """,
            (MOCK_USER_ID, clip_id, DEMO_CREATED_AT),
        )
        conn.execute("COMMIT;")
