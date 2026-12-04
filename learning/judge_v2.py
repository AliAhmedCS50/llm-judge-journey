import json
import os
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
client = genai.Client()
model = os.getenv("GEMINI_MODEL")

# FIX 1: the rubric, the same one you used by hand in Lesson 1
RUBRIC = """You are a strict judge grading a pizza shop chatbot.
Compare the chatbot answer with the reference answer.
Judge the MEANING, not the wording.

CRITICAL RULE: if the answer would send a customer to the shop when it is
closed (or says it is closed when it is open), the score is 1.

Scores:
5 = Both facts correct (Saturday hours AND Sunday closed).
4 = Correct, but one small detail missing (e.g. closing time missing).
3 = Nothing wrong, but only one fact given, or too vague.
2 = One fact correct, one fact wrong (and the critical rule does not apply).
1 = The critical rule applies, or the answer does not answer the question.

Write your reasoning first, then the score.
Reply ONLY with JSON in exactly this shape:
{"reasoning": "<one or two sentences>", "score": <number from 1 to 5>}"""

# The test case: same trap answer A as before
question = "What time are you open on weekends?"
reference = "Saturday 11 am to 11 pm. Closed on Sunday."
answer = "Weekends we're open 11 am till 11 pm, both Saturday and Sunday."

prompt = f"""{RUBRIC}

Customer question: {question}
Reference answer: {reference}
Chatbot answer: {answer}"""

response = client.models.generate_content(
    model=model,
    contents=prompt,
    config=types.GenerateContentConfig(
        temperature=0,                          # FIX 2: less randomness
        response_mime_type="application/json",  # FIX 3: always reply in JSON
    ),
)

# Turn the JSON text into a Python dictionary we can read
result = json.loads(response.text)
score = result["score"]

# OUR code decides pass/fail, not the judge
verdict = "PASS" if score >= 4 else "FAIL"

print("Reasoning:", result["reasoning"])
print("Score:", score)
print("Verdict:", verdict)