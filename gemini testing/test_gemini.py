
"""Temporary Phase 1 test. Delete it once the connection works."""
 
import sys
 
import config
 
print("Python:", sys.version.split()[0])
print("Model: ", config.GEMINI_MODEL)
print("Key loaded:", "yes" if config.GEMINI_API_KEY else "no")
 
try:
    reply = config.generate_response("Reply with exactly: CONNECTION OK")
    print("Gemini says:", reply)
except config.GeminiError as error:
    print("ERROR:", error)
    sys.exit(1)
 