from config import get_client, GEMINI_MODEL

client = get_client()

print("Testing model:", GEMINI_MODEL)

try:
    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents="Reply with exactly: CONNECTION OK"
    )

    print("Gemini says:", response.text)

except Exception as error:
    print("Error type:", type(error).__name__)
    print("Error details:", error)