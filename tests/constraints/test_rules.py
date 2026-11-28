from __future__ import annotations

from audio_musical_road.constraints.results import RuleOutcome, Severity
from audio_musical_road.constraints.rules import (
    RULES,
    DesignParameters,
    check_groove_depth_in_range,
    check_groove_width_minimum,
    check_large_interval,
    check_note_duration_minimum,
    check_repetition_distance_min,
    check_road_length_budget,
    check_speed_in_range,
    check_tight_tolerance,
)
from audio_musical_road.geometry.layout import Layout
from audio_musical_road.melody.schemas import Melody, MusicalEvent


def make_test_layout(
    speed_m_s: float = 13.88888888888889,  # 50 km/h
    groove_width_m: float = 0.024,
    depth_m: float = 0.004,
    total_length_m: float = 87.641,
    segment_reps: list[float] | None = None,
) -> Layout:
    """Create a minimal Layout for testing."""
    from audio_musical_road.geometry.grooves import Groove
    from audio_musical_road.geometry.layout import Segment, Transition

    if segment_reps is None:
        segment_reps = [0.053087] * 10  # Default 10 segments

    segments = []
    transitions = []
    cursor = 0.0

    for i, rep in enumerate(segment_reps):
        segment = Segment(
            segment_id=f"seg_{i + 1:04d}",
            event=MusicalEvent(
                id=f"note_{i}",
                source="manual",
                pitch_hz=440.0,
                midi_note=69,
                start_time_s=float(i) * 0.6,
                duration_s=0.6,
                confidence=1.0,
                voicing_flag=True,
                edited_by_user=False,
            ),
            start_chainage_m=cursor,
            end_chainage_m=cursor + rep * 100,  # 100 grooves per segment
            spacing_m=rep - groove_width_m,
            repetition_distance_m=rep,
            grooves=tuple(
                Groove(
                    chainage_m=cursor + j * rep,
                    groove_width_m=groove_width_m,
                    depth_m=depth_m,
                    note_id=f"note_{i}",
                    predicted_frequency_hz=440.0,
                )
                for j in range(100)
            ),
        )
        segments.append(segment)
        cursor = segment.end_chainage_m

        if i < len(segment_reps) - 1:
            transition = Transition(
                from_segment_id=f"seg_{i + 1:04d}",
                to_segment_id=f"seg_{i + 2:04d}",
                start_chainage_m=cursor,
                end_chainage_m=cursor + max(rep, segment_reps[i + 1]),
                length_m=max(rep, segment_reps[i + 1]),
            )
            transitions.append(transition)
            cursor = transition.end_chainage_m

    return Layout(
        speed_m_s=speed_m_s,
        groove_width_m=groove_width_m,
        depth_m=depth_m,
        calibration_factor=1.0,
        segments=tuple(segments),
        transitions=tuple(transitions),
        total_length_m=cursor,
    )


def make_test_params(
    speed_m_s: float = 13.88888888888889,
    groove_width_m: float = 0.024,
    groove_depth_m: float = 0.004,
    road_length_budget_m: float | None = None,
) -> DesignParameters:
    """Create DesignParameters for testing."""
    return DesignParameters(
        target_speed_m_s=speed_m_s,
        groove_width_m=groove_width_m,
        groove_depth_m=groove_depth_m,
        road_length_budget_m=road_length_budget_m,
    )


class TestSpeedInRange:
    def test_speed_in_range_passes_50kmh(self) -> None:
        """Test speed in range passes at 50 km/h."""
        layout = make_test_layout(speed_m_s=13.88888888888889)
        params = make_test_params(speed_m_s=13.88888888888889)
        outcome = check_speed_in_range(layout, params)
        assert isinstance(outcome, RuleOutcome)
        assert len(outcome.results) == 0  # No violations

    def test_speed_in_range_fails_70kmh(self) -> None:
        """Test speed in range fails at 70 km/h (above max)."""
        layout = make_test_layout(speed_m_s=19.444444444444443)  # 70 km/h
        params = make_test_params(speed_m_s=19.444444444444443)
        outcome = check_speed_in_range(layout, params)
        assert len(outcome.results) == 1
        result = outcome.results[0]
        assert result.severity == Severity.FAIL
        assert result.rule_name == "speed_in_range"
        assert "70" in result.message or "19.44" in result.message
        assert result.offending_value is not None
        assert result.limit is not None
        assert result.source != ""

    def test_speed_in_range_fails_30kmh(self) -> None:
        """Test speed in range fails at 30 km/h (below min)."""
        layout = make_test_layout(speed_m_s=8.333333333333334)  # 30 km/h
        params = make_test_params(speed_m_s=8.333333333333334)
        outcome = check_speed_in_range(layout, params)
        assert len(outcome.results) == 1
        result = outcome.results[0]
        assert result.severity == Severity.FAIL
        assert "30" in result.message or "8.33" in result.message
        assert result.source != ""


class TestDepthInRange:
    def test_depth_in_range_passes_4mm(self) -> None:
        """Test depth in range passes at 4 mm."""
        layout = make_test_layout(depth_m=0.004)
        params = make_test_params(groove_depth_m=0.004)
        outcome = check_groove_depth_in_range(layout, params)
        assert len(outcome.results) == 0

    def test_depth_in_range_fails_2mm(self) -> None:
        """Test depth in range fails at 2 mm (below min)."""
        layout = make_test_layout(depth_m=0.002)
        params = make_test_params(groove_depth_m=0.002)
        outcome = check_groove_depth_in_range(layout, params)
        assert len(outcome.results) == 1
        result = outcome.results[0]
        assert result.severity == Severity.FAIL
        assert result.rule_name == "groove_depth_in_range"
        assert result.source != ""

    def test_depth_in_range_fails_6mm(self) -> None:
        """Test depth in range fails at 6 mm (above max)."""
        layout = make_test_layout(depth_m=0.006)
        params = make_test_params(groove_depth_m=0.006)
        outcome = check_groove_depth_in_range(layout, params)
        assert len(outcome.results) == 1
        result = outcome.results[0]
        assert result.severity == Severity.FAIL
        assert result.source != ""


class TestWidthMinimum:
    def test_width_minimum_passes_24mm(self) -> None:
        """Test width minimum passes at 24 mm."""
        layout = make_test_layout(groove_width_m=0.024)
        params = make_test_params(groove_width_m=0.024)
        outcome = check_groove_width_minimum(layout, params)
        assert len(outcome.results) == 0

    def test_width_minimum_fails_18mm(self) -> None:
        """Test width minimum fails at 18 mm (below min)."""
        layout = make_test_layout(groove_width_m=0.018)
        params = make_test_params(groove_width_m=0.018)
        outcome = check_groove_width_minimum(layout, params)
        assert len(outcome.results) == 1
        result = outcome.results[0]
        assert result.severity == Severity.FAIL
        assert result.rule_name == "groove_width_minimum"
        assert result.source != ""


class TestRepetitionDistanceMin:
    def test_repetition_distance_passes_at_50mm(self) -> None:
        """Test repetition distance passes at 50 mm."""
        layout = make_test_layout(segment_reps=[0.05] * 10)
        params = make_test_params()
        outcome = check_repetition_distance_min(layout, params)
        assert len(outcome.results) == 0

    def test_repetition_distance_fails_below_30mm(self) -> None:
        """Test repetition distance fails below 30 mm."""
        layout = make_test_layout(segment_reps=[0.025] * 10)
        params = make_test_params()
        outcome = check_repetition_distance_min(layout, params)
        assert len(outcome.results) == 10  # One per segment
        for result in outcome.results:
            assert result.severity == Severity.FAIL
            assert result.rule_name == "repetition_distance_min"
            assert result.source != ""


class TestRoadBudget:
    def test_road_budget_passes_within(self) -> None:
        """Test road budget passes when within budget."""
        layout = make_test_layout()
        params = make_test_params(road_length_budget_m=100.0)
        outcome = check_road_length_budget(layout, params)
        assert len(outcome.results) == 0

    def test_road_budget_fails_over(self) -> None:
        """Test road budget fails when over budget."""
        # Create a layout with a very large total length
        layout = make_test_layout(segment_reps=[0.053087] * 50)  # Many segments = long road
        params = make_test_params(road_length_budget_m=100.0)
        outcome = check_road_length_budget(layout, params)
        assert len(outcome.results) == 1
        result = outcome.results[0]
        assert result.severity == Severity.FAIL
        assert result.rule_name == "road_length_budget"
        assert result.source != ""

    def test_road_budget_skipped_when_none(self) -> None:
        """Test road budget is skipped when budget is None."""
        layout = make_test_layout(segment_reps=[0.053087] * 50)
        params = make_test_params(road_length_budget_m=None)
        outcome = check_road_length_budget(layout, params)
        assert len(outcome.results) == 0


class TestTightTolerance:
    def test_tight_tolerance_warns_near_threshold(self) -> None:
        """Test tight tolerance warns when near minimum."""
        # min_rep = 0.030, margin = 0.002, so warn when rep < 0.032
        layout = make_test_layout(segment_reps=[0.031] * 10)
        params = make_test_params()
        outcome = check_tight_tolerance(layout, params)
        assert len(outcome.results) == 10  # One per segment
        for result in outcome.results:
            assert result.severity == Severity.WARN
            assert result.rule_name == "tight_tolerance"
            assert result.source != ""

    def test_tight_tolerance_silent_well_inside(self) -> None:
        """Test tight tolerance is silent when well inside limit."""
        layout = make_test_layout(segment_reps=[0.05] * 10)
        params = make_test_params()
        outcome = check_tight_tolerance(layout, params)
        assert len(outcome.results) == 0


class TestNoteDurationMinimum:
    def test_note_duration_warns_below_min(self) -> None:
        """Test note duration warns when below minimum."""
        layout = make_test_layout()
        params = make_test_params()
        # Create melody with short notes
        melody = Melody(
            melody_id="test",
            source="manual",
            events=[
                MusicalEvent(
                    id="short_01",
                    source="manual",
                    pitch_hz=440.0,
                    midi_note=69,
                    start_time_s=0.0,
                    duration_s=0.05,  # Below 0.1s default
                    confidence=1.0,
                    voicing_flag=True,
                    edited_by_user=False,
                ),
            ],
        )
        outcome = check_note_duration_minimum(layout, params, melody)
        assert len(outcome.results) == 1
        result = outcome.results[0]
        assert result.severity == Severity.WARN
        assert result.rule_name == "note_duration_minimum"
        assert result.source != ""

    def test_note_duration_silent_at_min(self) -> None:
        """Test note duration is silent at minimum."""
        layout = make_test_layout()
        params = make_test_params()
        melody = Melody(
            melody_id="test",
            source="manual",
            events=[
                MusicalEvent(
                    id="normal_01",
                    source="manual",
                    pitch_hz=440.0,
                    midi_note=69,
                    start_time_s=0.0,
                    duration_s=0.1,  # At minimum
                    confidence=1.0,
                    voicing_flag=True,
                    edited_by_user=False,
                ),
            ],
        )
        outcome = check_note_duration_minimum(layout, params, melody)
        assert len(outcome.results) == 0


class TestLargeInterval:
    def test_large_interval_warns_above_12_semitones(self) -> None:
        """Test large interval warns above 12 semitones."""
        layout = make_test_layout()
        params = make_test_params()
        melody = Melody(
            melody_id="test",
            source="manual",
            events=[
                MusicalEvent(
                    id="note_01",
                    source="manual",
                    pitch_hz=440.0,
                    midi_note=69,
                    start_time_s=0.0,
                    duration_s=0.5,
                    confidence=1.0,
                    voicing_flag=True,
                    edited_by_user=False,
                ),
                MusicalEvent(
                    id="note_02",
                    source="manual",
                    pitch_hz=880.0 * 4,  # 3 octaves up = 36 semitones
                    midi_note=69 + 36,
                    start_time_s=0.5,
                    duration_s=0.5,
                    confidence=1.0,
                    voicing_flag=True,
                    edited_by_user=False,
                ),
            ],
        )
        outcome = check_large_interval(layout, params, melody)
        assert len(outcome.results) == 1
        result = outcome.results[0]
        assert result.severity == Severity.WARN
        assert result.rule_name == "large_interval"
        assert result.source != ""

    def test_large_interval_silent_at_12_semitones(self) -> None:
        """Test large interval is silent at exactly 12 semitones."""
        layout = make_test_layout()
        params = make_test_params()
        melody = Melody(
            melody_id="test",
            source="manual",
            events=[
                MusicalEvent(
                    id="note_01",
                    source="manual",
                    pitch_hz=440.0,
                    midi_note=69,
                    start_time_s=0.0,
                    duration_s=0.5,
                    confidence=1.0,
                    voicing_flag=True,
                    edited_by_user=False,
                ),
                MusicalEvent(
                    id="note_02",
                    source="manual",
                    pitch_hz=880.0,  # Exactly 12 semitones up
                    midi_note=81,
                    start_time_s=0.5,
                    duration_s=0.5,
                    confidence=1.0,
                    voicing_flag=True,
                    edited_by_user=False,
                ),
            ],
        )
        outcome = check_large_interval(layout, params, melody)
        assert len(outcome.results) == 0


class TestRulesCarrySource:
    def test_each_rule_carries_source_string(self) -> None:
        """Test that each rule result carries a non-empty source string."""
        layout = make_test_layout()
        params = make_test_params()

        # Test all hard rules
        for rule_func in [
            check_speed_in_range,
            check_groove_depth_in_range,
            check_groove_width_minimum,
            check_repetition_distance_min,
        ]:
            outcome = rule_func(layout, params)
            if outcome.results:
                for result in outcome.results:
                    assert result.source != "", f"Rule {rule_func.__name__} missing source"

        # Test soft rules
        for rule_func in [check_tight_tolerance]:
            outcome = rule_func(layout, params)
            if outcome.results:
                for result in outcome.results:
                    assert result.source != "", f"Rule {rule_func.__name__} missing source"


class TestRulesOrder:
    def test_rules_list_has_hard_rules_first(self) -> None:
        """Test that RULES list has hard rules before soft rules."""
        # This is a structural test - the RULES tuple should have
        # hard rules (FAIL severity) before soft rules (WARN severity)
        hard_rule_names = {
            "speed_in_range",
            "groove_depth_in_range",
            "groove_width_minimum",
            "repetition_distance_min",
            "road_length_budget",
        }
        soft_rule_names = {
            "tight_tolerance",
            "note_duration_minimum",
            "large_interval",
        }

        # Check all hard rules come before soft rules in RULES
        seen_soft = False
        for rule in RULES:
            rule_name = rule.__name__.replace("check_", "")
            if rule_name in soft_rule_names:
                seen_soft = True
            elif rule_name in hard_rule_names:
                assert not seen_soft, f"Hard rule {rule_name} appears after soft rule"
