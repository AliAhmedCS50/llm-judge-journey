# LLM-as-a-Judge: QA for an AI chatbot

A proof of concept for evaluating an LLM-powered chatbot with an **LLM judge**.
It contains two apps, as in a real company:

| App | Role | File |
|---|---|---|
| **Slice Bot** | The product: a pizza shop customer chatbot (Gemini) that answers only from shop facts | `bot.py`, `chat_app.py` |
| **QA Dashboard** | The testing tool: an LLM judge grades the bot's answers with a rubric | `judge.py`, `judge_app.py` |

## How it works

```
data/eval_questions.json ──► Slice Bot answers LIVE ──► Judge (rubric + shop facts) ──► score 1-5 ──► PASS (>= 4) / FAIL
data/golden_set.json     ──► (pre-written answers + human scores) ──► Judge ──► compared with humans = judge calibration
```

- **Eval dataset** (`eval_questions.json`): questions + reference answers. Tests the **bot**.
- **Golden set** (`golden_set.json`): pre-written answers with **human scores**. Tests the **judge**.
- **Shop facts** (`shop_facts.txt`): the independent source of truth the judge checks against.
  It never comes from the bot under test, so a bug in the bot's prompt cannot become "the truth".

### The judge's rubric
- **Score 1 to 5**, with each level described. Pass/fail is decided in **code** (`score >= 4`), not by the LLM.
- **Critical rule:** wrong information that makes the customer act wrongly → 1
- **Hallucination rule:** claims not supported by the shop facts → at most 2
- **Unknown rule:** "I don't know, contact the shop" for unavailable info → 5
- JSON output; retries on 5xx and on 429 rate limits

## Project structure
```
bot.py               Chatbot brain: v1 (production) and v2 (buggy release) prompts
chat_app.py          Customer chat UI (Streamlit)
judge.py             Judge brain: rubric, shop facts, retries, pass/fail rule
judge_app.py         QA dashboard: Live check, Run full eval, Judge calibration
live_eval.py         Terminal version of the full eval
data/                Eval dataset, golden set, shop facts
learning/            Earlier lesson scripts (first judge, rubric, temperature experiments)
```

## Run it
```bash
python -m venv .venv
.venv\Scripts\Activate.ps1          # Windows PowerShell
pip install -r requirements.txt
copy .env.example .env              # then put your Gemini API key in .env

streamlit run chat_app.py           # the chatbot (customer view)
streamlit run judge_app.py          # the QA dashboard
python live_eval.py                 # full eval in the terminal
```
A free Gemini API key from Google AI Studio is enough. The free tier has per-minute and per-day limits.

## Results

### Regression test: v1 vs v2
v2 simulates a risky prompt change ("be more sales-friendly, avoid saying no") that also introduced a price typo.

| | v1 (production) | v2 (candidate) |
|---|---|---|
| Pass rate | **9/9 (100%)** | **6/9 (67%)** |
| Critical failures | 0 | 1: wrong Pepperoni price (Rs 1,050 instead of Rs 1,500) |
| Hallucinations | 0 | 1: invented a "crustless pizza bowl" when asked about gluten-free |
| Misleading answers | 0 | 1: implied delivery at 10 pm is possible (delivery ends 9:30 pm) |
| **Decision** | Keep | **Release blocked** |

### Judge calibration (golden set, 7 cases)
- Agreement with human scores: **7/7 (100%)**
- False passes (judge passed a bad answer): **0**
- False fails: **0**

Measured on the current judge (rubric + shop facts). With the earlier judge version the result was 6/7,
because borderline case D scored 3 instead of 4.

## What was learned
- A **clear rubric** made the judge stable. Temperature was a minor factor (tested by changing one thing at a time).
- **Human and judge can be wrong together**: an invented "24/7 delivery" claim passed both until a hallucination rule was added.
- The judge produced **false fails** when it only saw the per-question reference; giving it the full **shop facts** fixed this.
- **Pass rates are only comparable when the same judge version is used.**
- **429 / rate limits:** per-minute limits can be retried; per-day limits cannot.

## Release quality gate (pytest)
One command decides whether a bot version may be released:

```bash
pytest -v                                  # tests bot v1
$env:BOT_VERSION="v2"; pytest -v           # tests bot v2 (PowerShell)
```

| Gate | Blocks the release when |
|---|---|
| `test_every_case_ran` | any case could not run (API problem, reported separately from bot bugs) |
| `test_no_critical_failures` | any answer scores 1 (wrong info that makes the customer act wrongly) |
| `test_pass_rate` | fewer than 90% of answers pass |

The full eval runs once (a pytest fixture) and all three gates share the results.
Result for v1: **3 passed**.


## CI: GitHub Actions
The release gate runs on GitHub's servers from the **Actions** tab → **Release gate** → **Run workflow**,
with the bot version chosen as an input. The API key is stored in GitHub Secrets. It is triggered manually
because every run uses API quota.

Result for v2 (run on GitHub Actions): **blocked**
- `test_no_critical_failures` FAILED: Q5 wrong Pepperoni price (Rs 1,050), Q7 invented gluten-free options
- `test_pass_rate` FAILED: 78% (7/9), below 90%

Run-to-run variation: Q4 failed in an earlier local v2 run but passed on CI, while the critical-failure gate
blocked v2 both times. Runs take longer on the free tier because of rate-limit retries.


## Known issues and limitations
- **Borderline partial answers:** golden case D ("opens at 11 am", no closing time) has scored 3 or 4
  depending on the judge version. Possible fix: define "small detail" in the rubric.
- **Same model family:** Gemini judges Gemini, which risks self-preference bias. A judge from a different provider would be stronger.
- **Small dataset:** 9 eval questions and 7 golden cases. Real suites use hundreds, often taken from real user questions.
- **Single-turn only:** multi-turn conversations are not tested yet.
- **Free tier:** low daily limits on stronger models; calibration and evals can run out of quota.

## Next steps
- pytest quality gate: block the release on any critical failure or a pass rate below threshold
- GitHub Actions CI to run the gate automatically
- Compare with a framework such as DeepEval or promptfoo