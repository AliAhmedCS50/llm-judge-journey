from dotenv import load_dotenv
from google import genai

load_dotenv()            # 1. read GEMINI_API_KEY from your .env file
client = genai.Client()  # 2. connect to Gemini using that key

# 3. ask for all models and print only the "flash" ones (fast + free-tier friendly)
for model in client.models.list():
    if "flash" in model.name:
        print(model.name)