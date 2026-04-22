import os
from dotenv import load_dotenv, find_dotenv

# Find and print the location of the .env file being used
dotenv_path = find_dotenv()
if dotenv_path:
    print(f"--- Loading .env file from: {dotenv_path} ---")
    load_dotenv(dotenv_path=dotenv_path)
else:
    print("--- No .env file found. Reading from system environment. ---")

# Get the variables
key = os.getenv("SOCIAL_AUTH_GOOGLE_OAUTH2_KEY")
secret = os.getenv("SOCIAL_AUTH_GOOGLE_OAUTH2_SECRET")

print("\n--- Values read by os.getenv() ---")
print(f"GOOGLE CLIENT ID: {key}")
print(f"GOOGLE CLIENT SECRET: {secret}")