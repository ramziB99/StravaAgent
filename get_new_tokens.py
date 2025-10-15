import os
import requests
from flask import Flask, request, redirect
from dotenv import load_dotenv

load_dotenv()

# --- Configuration ---
CLIENT_ID = os.getenv("STRAVA_CLIENT_ID")
CLIENT_SECRET = os.getenv("STRAVA_CLIENT_SECRET")
REDIRECT_URI = "http://localhost:5000/callback"
AUTH_URL = "https://www.strava.com/oauth/authorize"
TOKEN_URL = "https://www.strava.com/oauth/token"

# This is the corrected scope that asks for permission to read activities
SCOPE = "read_all,activity:read_all"

app = Flask(__name__)

@app.route('/')
def login():
    auth_link = (
        f"{AUTH_URL}?client_id={CLIENT_ID}"
        f"&redirect_uri={REDIRECT_URI}"
        f"&response_type=code"
        f"&scope={SCOPE}"
    )
    return redirect(auth_link)

@app.route('/callback')
def callback():
    auth_code = request.args.get('code')
    token_payload = {
        "client_id": CLIENT_ID, "client_secret": CLIENT_SECRET,
        "code": auth_code, "grant_type": "authorization_code"
    }
    response = requests.post(TOKEN_URL, data=token_payload)
    tokens = response.json()
    
    print("\n✅ New Tokens with Activity Permissions:")
    print("--------------------------------")
    print(f"Access Token: {tokens['access_token']}")
    print(f"Refresh Token: {tokens['refresh_token']}")
    print("--------------------------------")
    print("\nCopy these into your .env file, then stop this script (Ctrl+C).")

    return "Authentication successful! Check terminal for new tokens."

if __name__ == '__main__':
    # We need Flask for this one-time step
    # You might need to run: pip install Flask
    app.run(port=5000)