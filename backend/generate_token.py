# generate_token.py
import os
import pickle
from dotenv import load_dotenv
from google_auth_oauthlib.flow import InstalledAppFlow

# Load environment variables from .env file
load_dotenv()

# Sirf read-only access chahiye
SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]

# Aapki client_config dictionary (pehle se defined hai)
CLIENT_ID = os.getenv("CLIENT_ID")
CLIENT_SECRET = os.getenv("CLIENT_SECRET")

client_config = {
    "installed": {
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
        "redirect_uris": ["http://localhost"],
        "auth_uri": "https://accounts.google.com/o/oauth2/auth",
        "token_uri": "https://oauth2.googleapis.com/token"
    }
}

def generate_token():
    # OAuth flow initialize karo using client_config
    flow = InstalledAppFlow.from_client_config(client_config, SCOPES)
    # Ye line ek local server chalayegi aur browser open karegi for authentication
    creds = flow.run_local_server(port=0) # 'port=0' ka matlab koi bhi available port use karo[reference:1]

    # Credentials ko token.pickle file mein save karo
    with open("token.pickle", "wb") as token:
        pickle.dump(creds, token)
    print("✅ token.pickle successfully created!")

if __name__ == "__main__":
    generate_token()