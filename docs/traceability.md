# Deliverable 7 — Traceability matrix

One row per acceptance criterion. `docs/backlog.md` section 4d defines each AC; `docs/design/` holds the two design docs.

| Evidence ID | Story ID | AC ID | Test name |
|---|---|---|---|
| E-12, E-13 | S-1 | AC-1 | test_ac1_record_and_stop_displays_playback |
| E-12, E-18 | S-2 | AC-2 | Not yet written |
| E-14, E-15 | S-3 | AC-3 | Not yet written |
| E-14, E-15 | S-4 | AC-4 | Not yet written |
| E-9, E-10, E-18, A-3 | S-5 | AC-5 | Not yet written |
| E-3, E-4, E-11 | S-6 | AC-6 | Not yet written |
| E-8, E-16, A-4 | S-7 | AC-7 | test_ac7_valid_audio_upload_displays_playback |
| A-2 | S-8 | AC-8 | Not yet written |
| A-1, E-16, A-4 | S-9 | AC-9 | Not yet written |
| E-2, A-2 | S-10 | AC-10 | Not yet written |
| A-5 | S-11 | AC-11.1 | Planned, not yet written: test_ac11_recording_upload_and_published_clip_are_transcribed |
| A-5 | S-11 | AC-11.2 | Planned, not yet written: test_ac11_save_and_playback_do_not_wait_for_transcription |
| A-5 | S-11 | AC-11.3 | Planned, not yet written: test_ac11_transcription_displayed_under_player |
| A-5 | S-11 | AC-11.4 | Planned, not yet written: test_ac11_states_displayed |
| A-5 | S-11 | AC-11.5 | Planned, not yet written: test_ac11_copy_transcription |
| A-5 | S-11 | AC-11.6 | Planned, not yet written: test_ac11_retry_failed_owner_only_and_conflict_when_not_failed; test_ac11_retry_failed_transcription |
| A-5 | S-11 | AC-11.7 | Planned, not yet written: test_ac11_silent_audio_completes_with_no_speech |
| A-5 | S-11 | AC-11.8 | Planned, not yet written: test_ac11_language_detected_and_stored; test_ac11_transcription_displayed_under_player |
| A-5 | S-11 | AC-11.9 | Planned, not yet written: test_ac11_existing_clips_backfilled_with_bytes_unchanged |
| A-5 | S-11 | AC-11.10 | Planned, not yet written: test_ac11_replacement_and_deletion_remove_transcription; test_ac11_late_result_for_replaced_clip_is_discarded |
| A-5 | S-11 | AC-11.11 | Planned, not yet written: test_ac11_failures_leave_clip_and_audio_intact; test_ac11_worker_never_writes_clips_table |
| A-5 | S-11 | AC-11.12 | Planned, not yet written: test_ac11_completed_transcription_survives_restart; test_ac11_processing_job_recovered_after_kill; test_ac11_max_attempts_marks_interrupted |
| A-5 | S-11 | AC-11.13 | Planned, not yet written: test_ac11_model_loaded_once; test_ac11_disabled_reports_disabled_and_rejects_request |

S-11 rows (added 2026-12-11) list planned test names only; `docs/design/S-11.md` §9 gives each test's file. No S-11 test exists or has passed yet.
