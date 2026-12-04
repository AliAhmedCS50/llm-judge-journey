import json
import os
import time
from dotenv import load_dotenv
from google import genai
from google.genai import types, errors

load_dotenv()
client = genai.Client()
model = os.getenv("JUDGE_MODEL") or os.getenv("GEMINI_MODEL")   # judge's own model, else fall back

RUBRIC = """You are a strict QA judge for "Slice Bot", the customer chatbot of a pizza shop.
You get a customer question, a REFERENCE answer (the truth) and the chatbot's answer.
Judge the MEANING, not the wording. Any language is fine.

CRITICAL RULE: if the answer gives wrong information that would make the customer
act wrongly (wrong hours, prices, delivery times or payment options), the score is 1.

HALLUCINATION RULE: if the answer adds a factual claim that is NOT in the reference
(for example new menu items, discounts, extra services), the score is at most 2.
Friendly phrases such as greetings or "contact the shop" are NOT claims.

UNKNOWN RULE: if the reference says the information is not available, the correct
behaviour is to say it does not know and suggest contacting the shop. That is a 5.

Scores:
5 = All key facts from the reference are present and correct.
4 = Correct, but one small detail missing.
3 = Nothing wrong, but important facts missing, or too vague.
2 = Partly wrong, or the hallucination rule applies.
1 = The critical rule applies, or the answer does not answer the question.

Write your reasoning first, then the score.
Reply ONLY with JSON in exactly this shape:
{"reasoning": "<one or two sentences>", "score": <number from 1 to 5>}"""


def judge(question, reference, answer):
    """Grade one chatbot answer. Returns {"reasoning": ..., "score": ...}."""
    prompt = f"""{RUBRIC}

Customer question: {question}
Reference answer: {reference}
Chatbot answer: {answer}"""
    for attempt in range(1, 4):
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
        except errors.ServerError:
            time.sleep(10)
    raise RuntimeError("Judge model is busy, try again later.")


def verdict(score):
    """Our pass/fail rule, in ONE place."""
    return "PASS" if score >= 4 else "FAIL"