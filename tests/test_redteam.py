"""Red-team regression: disguised sensitive values must not reach the external model; detector time stays bounded."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "bench"))
import redteam  # noqa: E402

KNOWN_LIMITS = {"name unlisted arabic", "health only"}   # documented in docs/20; not solved by rules


def test_redteam_bypasses_only_known_limits():
    total, bypass = redteam.run(verbose=False)
    assert set(bypass) <= KNOWN_LIMITS, bypass


def test_detector_time_is_bounded():
    assert redteam.dos_probe() < 1.0   # was 1.45 s on 8000 chars before the EMAIL lookbehind fix; ~0.05 s now
