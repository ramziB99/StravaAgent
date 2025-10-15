import os
import requests
import time
from fastapi import FastAPI, HTTPException
from dotenv import load_dotenv

import google.generativeai as genai

# --- Configuration & Setup ---
load_dotenv()
app = FastAPI()

try:
    gemini_api_key = os.getenv("GEMINI_API_KEY")
    if not gemini_api_key:
        raise ValueError("GEMINI_API_KEY not found in .env file")

    genai.configure(api_key=gemini_api_key)
    # We create the specific AI model object we'll be talking to.
    model = genai.GenerativeModel('gemini-2.5-flash-lite') 
    print("✅ Gemini client initialized successfully.")

except Exception as e:
    print(f"❌ Error initializing Gemini client: {e}")
    model = None

CLIENT_ID = os.getenv("STRAVA_CLIENT_ID")
CLIENT_SECRET = os.getenv("STRAVA_CLIENT_SECRET")
# Note: We will need to update these tokens in the .env file when they change
ACCESS_TOKEN = os.getenv("ACCESS_TOKEN")
REFRESH_TOKEN = os.getenv("REFRESH_TOKEN")
# The timestamp when your access token expires. For now, we'll assume it's valid.
# In a real app, you would have saved this from the auth step.
# Let's set it to 0 to force a refresh on the first run for demonstration.
TOKEN_EXPIRES_AT = 0 

STRAVA_API_BASE_URL = "https://www.strava.com/api/v3"
TOKEN_URL = "https://www.strava.com/oauth/token"

# --- Strava Token Refresh Logic ---

def get_valid_token():
    """
    Checks if the current access token is expired and refreshes it if needed.
    Returns a valid access token.
    """
    global ACCESS_TOKEN, REFRESH_TOKEN, TOKEN_EXPIRES_AT

    # Check if the token is expired or will expire in the next 5 minutes
    if time.time() > TOKEN_EXPIRES_AT - 300:
        print("Token is expired or about to expire, refreshing...")

        refresh_payload = {
            "client_id": CLIENT_ID,
            "client_secret": CLIENT_SECRET,
            "grant_type": "refresh_token",
            "refresh_token": REFRESH_TOKEN
        }

        response = requests.post(TOKEN_URL, data=refresh_payload)

        if response.status_code != 200:
            print("Error refreshing token:")
            print(response.json())
            raise HTTPException(status_code=500, detail="Could not refresh Strava token")

        new_tokens = response.json()

        # Update our global variables
        ACCESS_TOKEN = new_tokens["access_token"]
        REFRESH_TOKEN = new_tokens["refresh_token"]
        TOKEN_EXPIRES_AT = new_tokens["expires_at"]

        print("✅ Token successfully refreshed!")
        print("IMPORTANT: You should manually update your .env file with these new tokens for the next time you run the app.")
        print(f"New Access Token: {ACCESS_TOKEN}")
        print(f"New Refresh Token: {REFRESH_TOKEN}")

    return ACCESS_TOKEN

# --- API Endpoints ---

@app.get("/")
def read_root():
    return {"message": "Welcome to your Strava AI Agent!"}

@app.get("/athlete")
def get_athlete_data():
    """
    Fetches the authenticated athlete's profile data from Strava.
    """
    token = get_valid_token()
    headers = {"Authorization": f"Bearer {token}"}

    response = requests.get(f"{STRAVA_API_BASE_URL}/athlete", headers=headers)

    if response.status_code == 200:
        return response.json()
    else:
        raise HTTPException(status_code=response.status_code, detail=response.json())

@app.get("/activities")
def get_athlete_activities():
    """
    Fetches the authenticated athlete's recent activities.
    """
    token = get_valid_token()
    headers = {"Authorization": f"Bearer {token}"}
    # Fetch the 5 most recent activities
    params = {"per_page": 5, "page": 1}

    response = requests.get(f"{STRAVA_API_BASE_URL}/athlete/activities", headers=headers, params=params)

    if response.status_code == 200:
        return response.json()
    else:
        raise HTTPException(status_code=response.status_code, detail=response.json())
    

# --- NEW AI Endpoint ---

@app.get("/generate-workout")
def generate_workout_suggestion():
    # Step 1: Get data from Strava.
    print("Fetching Strava activities...")
    token = get_valid_token()
    headers = {"Authorization": f"Bearer {token}"}
    params = {"per_page": 5, "page": 1} # Get the last 5 activities
    
    response = requests.get(f"{STRAVA_API_BASE_URL}/athlete/activities", headers=headers, params=params)
    
    if response.status_code != 200:
        # If something goes wrong, return an error
        raise HTTPException(status_code=response.status_code, detail="Failed to fetch Strava activities.")
    
    activities = response.json()
    
    # For now, let's just return the activities to confirm this step works
    # Step 2: Prepare a prompt for Gemini.
    print("Formatting data for prompt...")
    activity_summary = ""
    for activity in activities:
        activity_name = activity.get("name", "N/A")
        activity_type = activity.get("type", "N/A")
        distance_km = round(activity.get("distance", 0) / 1000, 2)
        duration_min = round(activity.get("moving_time", 0) / 60, 2)
        
        activity_summary += (
            f"- Activity: '{activity_name}' ({activity_type}), "
            f"Distance: {distance_km} km, Duration: {duration_min} minutes.\n"
        )

    prompt = (
        "You are a friendly and encouraging AI sports coach. Your goal is to provide a specific, actionable workout suggestion for tomorrow based on the user's recent Strava activities. Keep the suggestion concise and focused.\n\n"
        "Here are my last 5 activities from Strava:\n"
        f"{activity_summary}\n"
        "Based on this, what is one specific workout I should do tomorrow? ."
    )
    
   # Step 3: Call Gemini and return the result.
    print("Sending prompt to Gemini...")
    try:
        response = model.generate_content(prompt)
        ai_response = response.text
        
        # Return the final, structured response
        return {
            "based_on_activities": activity_summary,
            "ai_workout_suggestion": ai_response
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"An error occurred with the Gemini API: {e}")