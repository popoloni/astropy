import os

api_key = os.getenv('ANTHROPIC_API_KEY')
if api_key:
    print("ANTHROPIC_API_KEY is set.")
else:
    print("ANTHROPIC_API_KEY is not set.")
