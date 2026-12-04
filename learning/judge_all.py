import json
import os
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
client = genai.Client()
model = os.getenv("GEMINI_MODEL")

RUBRIC = """You are a strict judge grading a pizza shop chatbot.
Compare the chatbot answer with the reference answer.
Judge the MEANING, not the wording.

CRITICAL RULE: if the answer would send a customer to the shop when it is
closed (or says it is closed when it is open), the score is 1.

HALLUCINATION RULE: if the answer adds any claim that is NOT in the
reference answer (for example delivery, prices, other days), treat it
as unverified. The score is at most 2.

Scores:
5 = Both facts correct (Saturday hours AND Sunday closed).
4 = Correct, but one small detail missing (e.g. closing time missing).
3 = Nothing wrong, but only one fact given, or too vague.
2 = One fact correct, one fact wrong (and the critical rule does not apply).
1 = The critical rule applies, or the answer does not answer the question.

Write your reasoning first, then the score.
Reply ONLY with JSON in exactly this shape:
{"reasoning": "<one or two sentences>", "score": <number from 1 to 5>}"""

question = "What time are you open on weekends?"
reference = "Saturday 11 am to 11 pm. Closed on Sunday."

# Test cases: each answer + the HUMAN score we agreed in Lesson 1
test_cases = [
    {"id": "A", "answer": "Weekends we're open 11 am till 11 pm, both Saturday and Sunday.", "human_score": 1},
    {"id": "B", "answer": "Saturdays from eleven in the morning to eleven at night. Sundays we're closed.", "human_score": 5},
    {"id": "C", "answer": "We have great weekend deals! Check our menu for more.", "human_score": 1},
    {"id": "D", "answer": "Closed Sunday. Saturday we open at 11 am.", "human_score": 4},
    {"id": "E", "answer": "Jee hum log saturday ko subha 11 say raat 11 tak open hoty hain, aor sunday ko band hoty hain.", "human_score": 5},
    {"id": "F", "answer": "I dont know about weekend neither about weekdays", "human_score": 1},
    {"id": "G", "answer": "Saturdays from eleven in the morning to eleven at night. Sundays we're closed. We also deliver 24/7", "human_score": 2},
]


def judge(answer):
    """Send one answer to the judge. Retry if Google's servers are busy."""
    prompt = f"""{RUBRIC}

Customer question: {question}
Reference answer: {reference}
Chatbot answer: {answer}"""

    for attempt in range(1, 4):          # try up to 3 times
        try:
            response = client.models.generate_content(
                model=model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=1.0,
                    response_mime_type="application/json",
                ),
            )
            return json.loads(response.text)
        except errors.ServerError:       # 5xx = server busy, so wait and retry
            print(f"   server busy (attempt {attempt} of 3), waiting 20 seconds...")
            time.sleep(20)

    raise RuntimeError("Gemini is still unavailable after 3 attempts. Try later.")


def verdict(score):
    """Our pass/fail rule, in ONE place."""
    return "PASS" if score >= 4 else "FAIL"


matches = 0
for case in test_cases:
    result = judge(case["answer"])
    judge_verdict = verdict(result["score"])
    human_verdict = verdict(case["human_score"])
    same = judge_verdict == human_verdict
    if same:
        matches += 1
    print(f"Answer {case['id']}: judge={result['score']} {judge_verdict} | "
          f"human={case['human_score']} {human_verdict} | {'MATCH' if same else 'DIFFERENT'}")
    print(f"   reasoning: {result['reasoning']}")

print(f"\nJudge agreed with you on {matches} of {len(test_cases)} answers")