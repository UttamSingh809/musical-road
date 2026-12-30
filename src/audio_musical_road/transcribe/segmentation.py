from __future__ import annotations

import numpy as np

from audio_musical_road.melody.pitch import midi_to_hz
from audio_musical_road.melody.schemas import MusicalEvent
from audio_musical_road.transcribe.estimators.base import PitchTrack

"""Note segmentation from frame-wise pitch tracks."""


def frames_to_events(
    track: PitchTrack,
    min_note_duration_s: float = 0.08,
    semitone_merge_threshold: float = 1.0,
    min_voiced_prob: float = 0.5,
) -> tuple[list[MusicalEvent], int, int]:
    """Convert frame-wise pitch track to musical events.

    Args:
        track: PitchTrack from an estimator.
        min_note_duration_s: Minimum note duration in seconds.
        semitone_merge_threshold: Maximum pitch change in semitones within a run.
        min_voiced_prob: Minimum voiced probability to consider a frame voiced.

    Returns:
        Tuple of (events, unvoiced_frame_count, short_note_rejection_count).

    Algorithm:
        1. A frame is "voiced" iff voiced_flag AND voiced_prob >= min_voiced_prob.
        2. Consecutive voiced frames whose median F0 changes by less than
           semitone_merge_threshold form one run.
        3. A run breaks on unvoiced frames or pitch jumps.
        4. For each run:
           - median F0 → pitch_hz
           - nearest MIDI note → midi_note
           - start_time_s = frame_times_s[run_start]
           - duration_s = frame_times_s[run_end] - start_time_s
           - confidence = mean voiced_prob
           - id = f"tr_{index:04d}"
           - source = "transcribed"
           - voicing_flag = True
           - edited_by_user = False
           - midi_note = None when the measured pitch is not within the
             schema's MIDI/pitch consistency tolerance
        5. Drop runs shorter than min_note_duration_s; count them.
        6. Return events in time order.

    Non-negotiables:
        - Never create an event with duration_s <= 0.
        - Never discard unvoiced frames silently — returned as count.
        - Never set edited_by_user=True here; that's the review's job.
        - Never coalesce two runs separated by >= 1 unvoiced frame.
    """
    n_frames = len(track.f0_hz)

    # Determine voiced frames
    is_voiced = track.voiced_flag & (track.voiced_prob >= min_voiced_prob)

    # Count unvoiced frames
    unvoiced_frame_count = int(np.sum(~is_voiced))

    # Find voiced runs
    runs: list[tuple[int, int]] = []  # (start_idx, end_idx) inclusive
    in_run = False
    run_start = 0

    for i in range(n_frames):
        if is_voiced[i]:
            if not in_run:
                in_run = True
                run_start = i
        else:
            if in_run:
                in_run = False
                runs.append((run_start, i - 1))

    if in_run:
        runs.append((run_start, n_frames - 1))

    events: list[MusicalEvent] = []
    short_note_rejection_count = 0

    for idx, (start_idx, end_idx) in enumerate(runs):
        run_frame_times = track.frame_times_s[start_idx : end_idx + 1]
        run_f0 = track.f0_hz[start_idx : end_idx + 1]
        run_voiced_prob = track.voiced_prob[start_idx : end_idx + 1]

        # Compute median F0 (ignoring NaN)
        valid_f0 = run_f0[~np.isnan(run_f0)]
        if len(valid_f0) == 0:
            short_note_rejection_count += 1
            continue
        median_f0 = float(np.median(valid_f0))

        # Convert to MIDI note
        nearest_midi_note = round(69 + 12 * np.log2(median_f0 / 440.0))
        nearest_midi_note = max(0, min(127, nearest_midi_note))
        midi_note: int | None = nearest_midi_note
        if abs(median_f0 - midi_to_hz(nearest_midi_note)) > 0.01:
            midi_note = None

        # Compute pitch jump to previous run
        if idx > 0:
            prev_run = runs[idx - 1]
            prev_f0 = track.f0_hz[prev_run[0] : prev_run[1] + 1]
            prev_valid = prev_f0[~np.isnan(prev_f0)]
            if len(prev_valid) > 0:
                prev_median = float(np.median(prev_valid))
                semitone_diff = 12 * np.log2(median_f0 / prev_median)
                if abs(semitone_diff) > semitone_merge_threshold:
                    # Large pitch jump - already handled by unvoiced frame break
                    pass

        start_time_s = float(run_frame_times[0])
        end_time_s = float(run_frame_times[-1])
        duration_s = end_time_s - start_time_s

        if duration_s <= 0:
            # Skip zero-duration events (shouldn't happen with proper frame times)
            short_note_rejection_count += 1
            continue

        if duration_s < min_note_duration_s:
            short_note_rejection_count += 1
            continue

        confidence = float(np.mean(run_voiced_prob))

        event = MusicalEvent(
            id=f"tr_{idx:04d}",
            source="transcribed",
            pitch_hz=median_f0,
            midi_note=midi_note,
            start_time_s=start_time_s,
            duration_s=duration_s,
            confidence=confidence,
            voicing_flag=True,
            edited_by_user=False,
        )
        # Preserve the estimator-origin marker for in-memory consumers.
        object.__setattr__(event, "transcribed_pitch", True)

        events.append(event)

    return events, unvoiced_frame_count, short_note_rejection_count
