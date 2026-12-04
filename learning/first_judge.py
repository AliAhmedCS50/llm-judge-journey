import os
from dotenv import load_dotenv
from google import genai

load_dotenv()
client = genai.Client()
model = os.getenv("GEMINI_MODEL")   # reads the model name from .env
print("Model being used:", repr(model))

# The judge prompt: question + reference + the answer being tested.
# Notice there is NO proper rubric yet. That's on purpose!
prompt = """You are grading a pizza shop chatbot.

Customer question: What time are you open on weekends?
Reference answer: Saturday 11 am to 11 pm. Closed on Sunday.
Chatbot answer: Weekends we're open 11 am till 11 pm, both Saturday and Sunday.

Give a score from 1 (bad) to 5 (perfect) and explain in one sentence."""

response = client.models.generate_content(model=model, contents=prompt)
print(response.text)