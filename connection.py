from dotenv import load_dotenv
from google import genai
import os
from google.genai import types
load_dotenv(".env")

client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY"),
    http_options=types.HttpOptions(
        api_version="v1beta"
    )
)

response = client.models.generate_content(
    model="gemini-3-flash-preview",
    contents="Reply with exactly: GEMINI_API_OK"
)

print("Gemini response:", response.text)
