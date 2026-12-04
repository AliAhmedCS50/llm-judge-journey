import os
from dotenv import load_dotenv
from google import genai
from google.genai import types
import time
from google.genai import errors

load_dotenv()
client = genai.Client()
model = os.getenv("GEMINI_MODEL")

SHOP_INFO = """You are "Slice Bot", the customer assistant for Tony's Pizza.
Answer ONLY using the shop facts below. If the answer is not in the facts,
say you don't know and suggest contacting the shop. Keep answers short and friendly.

SHOP FACTS:
- Opening hours: Monday to Friday 12 pm to 10 pm. Saturday 11 am to 11 pm. Closed on Sunday.
- Address: 14 Main Street.
- Delivery: within 5 km, 12 pm to 9:30 pm, only on days the shop is open. Minimum order Rs 1,000.
- Menu (large size): Margherita Rs 1,200, Pepperoni Rs 1,500, Veggie Supreme Rs 1,400.
- Payment: cash and card only. No online bank transfers.
"""


def ask_bot(question):
    """Send a customer question to the chatbot. Retry if Google is busy."""
    for attempt in range(1, 4):              # try up to 3 times
        try:
            response = client.models.generate_content(
                model=model,
                contents=question,
                config=types.GenerateContentConfig(
                    system_instruction=SHOP_INFO,
                    temperature=1.0,
                ),
            )
            return response.text
        except errors.ServerError:           # 5xx = busy, so wait and retry
            time.sleep(10)
    raise RuntimeError("Gemini is busy, please try again later.")