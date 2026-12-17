"""Release quality gate for Slice Bot.

Run (PowerShell):
    pytest -v                                 # tests bot v1
    $env:BOT_VERSION="v2"; pytest -v          # tests bot v2
"""
import json
import os
import time

import pytest

from bot import ask_bot
from judge import judge, verdict

BOT_VERSION = os.getenv("BOT_VERSION", "v1")   # which bot to test (default: v1)
MIN_PASS_RATE = 0.9                            # release needs 90% or more


@pytest.fixture(scope="module")
def results():
    """Run the full eval ONCE and share the results with every test below."""
    with open("data/eval_questions.json", encoding="utf-8") as f:
        cases = json.load(f)
    rows = []
    for case in cases:
        try:
            answer = ask_bot(case["question"], BOT_VERSION)
            result = judge(case["question"], case["reference"], answer)
            rows.append({**case, "answer": answer, "score": result["score"],
                         "verdict": verdict(result["score"]), "reasoning": result["reasoning"]})
        except RuntimeError as e:
            rows.append({**case, "answer": None, "score": None,
                         "verdict": "ERROR", "reasoning": str(e)})
        time.sleep(4)
    return rows


def describe(rows):
    """Readable list of cases for the failure message."""
    return "\n".join(f"  [{r['id']}] score {r['score']}: {r['reasoning']}" for r in rows)


def test_every_case_ran(results):
    errors = [r for r in results if r["verdict"] == "ERROR"]
    assert not errors, f"{len(errors)} case(s) could not run (API problem, not a bot bug):\n{describe(errors)}"


def test_no_critical_failures(results):
    critical = [r for r in results if r["score"] == 1]
    assert not critical, f"Bot {BOT_VERSION} gave critical wrong answers:\n{describe(critical)}"


def test_pass_rate(results):
    ran = [r for r in results if r["verdict"] != "ERROR"]
    passed = [r for r in ran if r["verdict"] == "PASS"]
    failed = [r for r in ran if r["verdict"] == "FAIL"]
    rate = len(passed) / len(ran) if ran else 0
    assert rate >= MIN_PASS_RATE, (
        f"Bot {BOT_VERSION} pass rate {rate:.0%} is below {MIN_PASS_RATE:.0%}. Failed:\n{describe(failed)}"
    )