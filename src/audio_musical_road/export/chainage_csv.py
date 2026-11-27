from __future__ import annotations

import hashlib
from pathlib import Path

from audio_musical_road.geometry.layout import Layout

CHAINAGE_HEADER = (
    "segment_id,event_id,chainage_m,groove_index,"
    "repetition_distance_m,groove_width_m,depth_m,"
    "predicted_frequency_hz"
)


def write_chainage_csv(layout: Layout, path: Path, overwrite: bool = False) -> str:
    """Write the chainage table and return its SHA-256 hex digest.

    Deterministic: fixed row order, fixed float formatting.

    Args:
        layout: The Layout to export.
        path: Output path.
        overwrite: If True, overwrite existing file. If False (default),
                   raise FileExistsError if file exists.

    Returns:
        SHA-256 hex digest of the exact bytes written.

    Raises:
        FileExistsError: If path exists and overwrite=False.
    """
    if path.exists() and not overwrite:
        raise FileExistsError(f"File already exists: {path}")

    # Create parent directories
    path.parent.mkdir(parents=True, exist_ok=True)

    # Build CSV content
    lines = [CHAINAGE_HEADER]

    for segment in layout.segments:
        for groove_idx, groove in enumerate(segment.grooves):
            line = (
                f"{segment.segment_id},"
                f"{groove.note_id},"
                f"{groove.chainage_m:.6f},"
                f"{groove_idx},"
                f"{segment.repetition_distance_m:.6f},"
                f"{groove.groove_width_m:.6f},"
                f"{groove.depth_m:.6f},"
                f"{groove.predicted_frequency_hz:.6f}"
            )
            lines.append(line)

    # Join with \n and add trailing newline
    content = "\n".join(lines) + "\n"
    content_bytes = content.encode("utf-8")

    # Compute SHA-256
    sha256_hash = hashlib.sha256(content_bytes).hexdigest()

    # Write file
    path.write_bytes(content_bytes)

    return sha256_hash
