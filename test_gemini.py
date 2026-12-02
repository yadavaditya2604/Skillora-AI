
import os
from dotenv import load_dotenv
from google import genai

# Load the API key
load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    print("ERROR: API key not found in .env file.")

else:
    try:
        # Connect to Gemini
        client = genai.Client(api_key=api_key)

        # Send a small test request
        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents="Reply with: Gemini connection successful!"
        )

        print("SUCCESS!")
        print(response.text)

    except Exception as error:
        print("CONNECTION ERROR:")
        print(error)
