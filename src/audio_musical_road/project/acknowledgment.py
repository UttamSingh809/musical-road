from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from audio_musical_road.errors import ConfirmationRequiredError
from audio_musical_road.safety import get_safety_banner


@dataclass(frozen=True)
class ReviewerAcknowledgment:
    """Immutable record of a reviewer's acknowledgment of the safety boundary.

    This record is required before DXF export is permitted. It captures
    the reviewer's identity, role, acknowledgment timestamp, and cryptographic
    verification of the project and safety banner.
    """

    reviewer_name: str
    reviewer_role: str
    acknowledged_utc: datetime
    acknowledged_project_hash: str
    acknowledged_banner: str

    @staticmethod
    def read_acknowledgment(path: Path) -> ReviewerAcknowledgment:
        """Read and validate an acknowledgment JSON file.

        Raises ConfirmationRequiredError if any field is missing or invalid.
        """
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception as exc:
            raise ConfirmationRequiredError(
                f"Cannot read acknowledgment file: {exc}"
            ) from exc

        required_fields = [
            "reviewer_name",
            "reviewer_role",
            "acknowledged_utc",
            "acknowledged_project_hash",
            "acknowledged_banner",
        ]
        missing = [f for f in required_fields if f not in data]
        if missing:
            raise ConfirmationRequiredError(
                f"Acknowledgment missing required fields: {', '.join(missing)}"
            )

        # Validate reviewer_name is non-empty
        if not isinstance(data["reviewer_name"], str) or not data["reviewer_name"].strip():
            raise ConfirmationRequiredError(
                "'reviewer_name' must be a non-empty string"
            )

        # Validate reviewer_role is non-empty
        if not isinstance(data["reviewer_role"], str) or not data["reviewer_role"].strip():
            raise ConfirmationRequiredError(
                "'reviewer_role' must be a non-empty string"
            )

        # Validate acknowledged_utc is ISO 8601
        try:
            acknowledged_utc = datetime.fromisoformat(data["acknowledged_utc"])
            if acknowledged_utc.tzinfo is None:
                # Treat naive as UTC
                acknowledged_utc = acknowledged_utc.replace(tzinfo=timezone.utc)
        except (ValueError, TypeError) as exc:
            raise ConfirmationRequiredError(
                f"'acknowledged_utc' must be ISO 8601: {exc}"
            ) from exc

        # Validate acknowledged_project_hash is 64-char lowercase hex
        ph = data["acknowledged_project_hash"]
        if (
            not isinstance(ph, str)
            or len(ph) != 64
            or not all(c in "0123456789abcdef" for c in ph)
        ):
            raise ConfirmationRequiredError(
                "'acknowledged_project_hash' must be a 64-char lowercase hex string"
            )

        # Validate acknowledged_banner matches canonical banner
        if data["acknowledged_banner"] != get_safety_banner():
            raise ConfirmationRequiredError(
                "'acknowledged_banner' must exactly match the canonical safety banner"
            )

        return ReviewerAcknowledgment(
            reviewer_name=data["reviewer_name"].strip(),
            reviewer_role=data["reviewer_role"].strip(),
            acknowledged_utc=acknowledged_utc,
            acknowledged_project_hash=data["acknowledged_project_hash"],
            acknowledged_banner=data["acknowledged_banner"],
        )

    @staticmethod
    def verify_acknowledgment(
        ack: ReviewerAcknowledgment,
        project: "ProjectFile",
    ) -> None:
        """Verify that an acknowledgment matches a project.

        Raises ConfirmationRequiredError if:
        - ack.acknowledged_project_hash != project.project_hash
        - ack.acknowledged_banner != project.safety_notice (which equals
          the canonical safety banner)
        - ack.reviewer_name or ack.reviewer_role is empty (already caught
          at read time, but double-checked here for consistency)
        """
        if ack.acknowledged_project_hash != project.project_hash:
            raise ConfirmationRequiredError(
                f"Project hash mismatch: "
                f"acknowledged={ack.acknowledged_project_hash[:12]}..."
                f", project={project.project_hash[:12]}..."
            )

        if ack.acknowledged_banner != project.safety_notice:
            raise ConfirmationRequiredError(
                f"Banner mismatch: "
                f"acknowledged={ack.acknowledged_banner[:60]}..."
                f", project={project.safety_notice[:60]}..."
            )

        if not ack.reviewer_name or not ack.reviewer_role:
            raise ConfirmationRequiredError(
                "'reviewer_name' and 'reviewer_role' must be non-empty"
            )

    @staticmethod
    def write_acknowledgment_template(
        project: "ProjectFile",
        path: Path,
        *,
        overwrite: bool = False,
    ) -> None:
        """Write a JSON template for a reviewer acknowledgment.

        The template has the correct project hash and banner pre-filled.
        The reviewer fills in reviewer_name, reviewer_role, and
        acknowledged_utc.

        Args:
            project: The project file being exported.
            path: Output path for the JSON template.
            overwrite: If True, overwrite existing file.

        Raises:
            FileExistsError: If path exists and overwrite=False.
        """
        if path.exists() and not overwrite:
            raise FileExistsError(f"Acknowledgment template already exists: {path}")

        path.parent.mkdir(parents=True, exist_ok=True)

        template = {
            "reviewer_name": "",
            "reviewer_role": "",
            "acknowledged_utc": datetime.now(timezone.utc).isoformat(),
            "acknowledged_project_hash": project.project_hash,
            "acknowledged_banner": project.safety_notice,
        }

        path.write_text(json.dumps(template, indent=2), encoding="utf-8")