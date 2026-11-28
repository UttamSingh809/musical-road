from __future__ import annotations

import subprocess
from pathlib import Path


def run_road_cmd(args: list[str]) -> subprocess.CompletedProcess:
    """Run road command and return result."""
    cmd = ["uv", "run", "road", *args]
    root = Path(__file__).parent.parent.parent
    return subprocess.run(cmd, capture_output=True, text=True, cwd=root)


class TestCLIConstraints:
    def test_compile_hard_failure_prints_rule_names(self) -> None:
        """Test that compile prints HARD rule names on failure.

        At 70 km/h, speed_in_range should fail and print the rule name.
        """
        import tempfile

        with tempfile.TemporaryDirectory() as tmpdir:
            out_dir = Path(tmpdir) / "m32_b"
            result = run_road_cmd(
                [
                    "compile",
                    "examples/reference_melody.csv",
                    "--speed-kmh",
                    "70",
                    "--width-mm",
                    "24",
                    "--depth-mm",
                    "4",
                    "--out",
                    str(out_dir),
                    "--force",
                ]
            )

            # Exit code should be 1 for hard failure
            assert result.returncode == 1

            # stderr should contain "HARD  speed_in_range"
            stderr = result.stderr
            assert "HARD  speed_in_range" in stderr, (
                f"Expected 'HARD  speed_in_range' in stderr, got: {stderr}"
            )

            # chainage.csv should NOT exist
            chainage_path = out_dir / "chainage.csv"
            assert not chainage_path.exists(), "chainage.csv should not exist on hard failure"
