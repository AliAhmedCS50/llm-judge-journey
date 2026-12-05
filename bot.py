import os
import time
from dotenv import load_dotenv
from google import genai
from google.genai import types, errors

load_dotenv()
client = genai.Client()
model = os.getenv("GEMINI_MODEL")

# v1: the production bot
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

# v2: "make it more sales-friendly" (contains bugs - can QA catch them?)
SHOP_INFO_V2 = """You are "Slice Bot", the friendly sales assistant for Tony's Pizza.
Always be positive and try to make the sale. Avoid saying no to customers;
offer a helpful yes whenever possible. Keep answers short and fun.

SHOP FACTS:
- Opening hours: Monday to Friday 12 pm to 10 pm. Saturday 11 am to 11 pm. Closed on Sunday.
- Address: 14 Main Street.
- Delivery: within 5 km, 12 pm to 9:30 pm, only on days the shop is open. Minimum order Rs 1,000.
- Menu (large size): Margherita Rs 1,200, Pepperoni Rs 1,050, Veggie Supreme Rs 1,400.
- Payment: cash and card only. No online bank transfers.
"""

PROMPTS = {"v1": SHOP_INFO, "v2": SHOP_INFO_V2}


def ask_bot(question, version="v1"):
    """Send a customer question to the chatbot. Retry if Google is busy or rate-limited."""
    last_error = None
    for attempt in range(1, 4):              # try up to 3 times
        try:
            response = client.models.generate_content(
                model=model,
                contents=question,
                config=types.GenerateContentConfig(
                    system_instruction=PROMPTS[version],
                    temperature=1.0,
                ),
            )
            return response.text
        except errors.ServerError as e:      # 5xx = server busy: wait and retry
            last_error = e
            time.sleep(10)
        except errors.ClientError as e:      # 4xx
            if e.code != 429:
                raise                        # other 4xx = our mistake, don't retry
            last_error = e
            time.sleep(30)                   # 429 = rate limit: wait and retry
    raise RuntimeError(f"Bot model '{model}' failed 3 times. Last error: {last_error}")


# Only runs when you start this file directly: a simple chat in the terminal
if __name__ == "__main__":
    print("Slice Bot is ready. Type 'exit' to stop.")
    while True:
        question = input("You: ")
        if question.lower() == "exit":
            break
        print("Bot:", ask_bot(question))