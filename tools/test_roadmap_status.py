"""Tests for tools/roadmap_status.py."""

import roadmap_status as rs

PLAN = """# Plan

## Iteration 0 — Sim first

- [x] Course generator
- [ ] Nav2 against the sim

## Iteration 1 — Rolling chassis

- [ ] Firmware

## Notes

No checklist here.
"""


def test_parses_sections_with_checklists_only():
    sections = rs.parse_iterations(PLAN)
    assert [t for t, _ in sections] == ["Iteration 0 — Sim first", "Iteration 1 — Rolling chassis"]
    assert sections[0][1] == [(True, "Course generator"), (False, "Nav2 against the sim")]


def test_render_counts_and_lists_current_open_items():
    text = rs.render(rs.parse_iterations(PLAN))
    assert "| Iteration 0 — Sim first | 1 | 1 |" in text
    assert "Still open in Iteration 0 — Sim first:" in text
    assert "- Nav2 against the sim" in text


def test_recorded_checklist_round_trips():
    sections = rs.parse_iterations(PLAN)
    recorded = rs.parse_recorded(rs.render(sections))
    assert recorded == rs.current_state(sections)


def test_changes_since_previous_review():
    before = rs.parse_recorded(rs.render(rs.parse_iterations(PLAN)))
    after_text = PLAN.replace("- [ ] Nav2 against the sim", "- [x] Nav2 against the sim")
    after_text = after_text.replace("- [ ] Firmware", "- [ ] Firmware: motor PID")
    text = rs.render(rs.parse_iterations(after_text), before)
    assert "- Done in Iteration 0 — Sim first: Nav2 against the sim" in text
    assert "- Added to Iteration 1 — Rolling chassis: Firmware: motor PID" in text
    assert "- Removed or reworded in Iteration 1 — Rolling chassis: Firmware" in text


def test_no_changes():
    sections = rs.parse_iterations(PLAN)
    text = rs.render(sections, rs.current_state(sections))
    assert "- No checklist items changed." in text


def test_real_plan_parses():
    sections = rs.parse_iterations(rs.ITERATIONS.read_text(encoding="utf-8"))
    titles = [t for t, _ in sections]
    assert titles[0].startswith("Iteration 0")
    assert any(t.startswith("Later") for t in titles)


def test_new_items_say_whether_they_are_done():
    before = rs.current_state(rs.parse_iterations(PLAN))
    text = rs.render(rs.parse_iterations(PLAN + "\n## Iteration 2 — Lidar\n\n- [x] Mast\n"), before)
    assert "- Added to Iteration 2 — Lidar (done): Mast" in text


def test_titles_and_items_with_colons_round_trip():
    plan = "## Iteration 8: Arm\n\n- [ ] Gripper: two fingers\n- [x] Wrist\n"
    sections = rs.parse_iterations(plan)
    assert rs.parse_recorded(rs.render(sections)) == {
        ("Iteration 8: Arm", "Gripper: two fingers"): False,
        ("Iteration 8: Arm", "Wrist"): True,
    }


def test_only_the_details_block_is_read():
    review = "## Next up\n\n#### Iteration 0 — Sim first\n\n- [ ] Not a recorded item\n\n" + rs.render(rs.parse_iterations(PLAN))
    assert rs.parse_recorded(review) == rs.current_state(rs.parse_iterations(PLAN))
