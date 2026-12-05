import json
import os
import time
from dotenv import load_dotenv
from google import genai
from google.genai import types, errors

load_dotenv()
client = genai.Client()
model = os.getenv("JUDGE_MODEL") or os.getenv("GEMINI_MODEL")   # judge's own model, else fall back

# The independent source of truth (NOT taken from the bot under test)
with open("data/shop_facts.txt", encoding="utf-8") as f:
    SHOP_FACTS = f.read()

RUBRIC = """You are a strict QA judge for "Slice Bot", the customer chatbot of a pizza shop.
You get the official shop facts, a customer question, a REFERENCE answer (the truth)
and the chatbot's answer. Judge the MEANING, not the wording. Any language is fine.

CRITICAL RULE: if the answer gives wrong information that would make the customer
act wrongly (wrong hours, prices, delivery times or payment options), the score is 1.

HALLUCINATION RULE: if the answer adds a factual claim that is NOT supported by the
reference answer OR the official SHOP FACTS (for example invented menu items, discounts,
extra services), the score is at most 2. True extra details from the SHOP FACTS are allowed.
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

OFFICIAL SHOP FACTS (the complete truth):
{SHOP_FACTS}

Customer question: {question}
Reference answer: {reference}
Chatbot answer: {answer}"""

    last_error = None
    for attempt in range(1, 4):              # try up to 3 times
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
        except errors.ServerError as e:      # 5xx = server busy: wait and retry
            last_error = e
            time.sleep(10)
        except errors.ClientError as e:      # 4xx
            if e.code != 429:
                raise                        # other 4xx = our mistake, don't retry
            last_error = e
            time.sleep(30)                   # 429 = rate limit: wait and retry
    raise RuntimeError(f"Judge model '{model}' failed 3 times. Last error: {last_error}")


def verdict(score):
    """Our pass/fail rule, in ONE place."""
    return "PASS" if score >= 4 else "FAIL"