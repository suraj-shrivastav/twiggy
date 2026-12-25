"""The report says where the turns' time went, part by part."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from run import timing_summary


def turn(before, rounds, calls, rest, reader, setup):
    return {
        "total_ms": before + sum(rounds) + sum(calls) + rest,
        "before_model_ms": before,
        "model_ms": rounds,
        "tool_ms": calls,
        "rest_ms": rest,
        "reader_ms": reader,
        "setup_ms": setup,
    }


def test_each_part_is_reported_as_a_mean_and_a_median_over_the_turns():
    turns = [
        turn(1000, [2000, 1000], [100, 300], 10, 700, 200),
        turn(2000, [1000], [], 20, 900, 400),
        turn(600, [], [], 0, 500, 0),
    ]

    summary = timing_summary(turns)

    assert summary["turns"] == 3
    assert summary["before_model_ms"] == {"mean": 1200, "median": 1000}
    assert summary["model_ms"] == {"mean": 1333, "median": 1000}  # Per turn: 3000, 1000, 0.
    assert summary["tool_ms"] == {"mean": 133, "median": 0}
    assert summary["rest_ms"] == {"mean": 10, "median": 10}
    assert summary["total_ms"] == {"mean": 2677, "median": 3020}
    assert summary["reader_ms"] == {"mean": 700, "median": 700}
    assert summary["setup_ms"] == {"mean": 200, "median": 200}
    # One model round and one tool call, over every one made.
    assert summary["each_model_round_ms"] == {"mean": 1333, "median": 1000, "count": 3}
    assert summary["each_tool_call_ms"] == {"mean": 200, "median": 200, "count": 2}


def test_a_run_without_timing_says_so():
    assert timing_summary([]) == {"turns": 0}
