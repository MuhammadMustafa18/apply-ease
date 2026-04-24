from langchain_google_community import GmailToolkit
from langchain_google_community.gmail.utils import build_resource_service
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
import os
import pickle
from dotenv import load_dotenv

load_dotenv()

CLIENT_ID = os.getenv("CLIENT_ID")
CLIENT_SECRET = os.getenv("CLIENT_SECRET")

SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]

client_config = {
    "installed": {
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
        "redirect_uris": ["http://localhost"],
        "auth_uri": "https://accounts.google.com/o/oauth2/auth",
        "token_uri": "https://oauth2.googleapis.com/token"
    }
}

# new creds in token.pickle
def get_gmail_service():
    creds = None
    if os.path.exists("token.pickle"):
        with open("token.pickle", "rb") as f:
            creds = pickle.load(f)
    
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            # ✅ Use client_config instead of file
            flow = InstalledAppFlow.from_client_config(client_config, SCOPES)
            creds = flow.run_local_server(port=0)
        with open("token.pickle", "wb") as f:
            pickle.dump(creds, f)
    
    return creds

def fetch_jd_from_gmail(query: str = "subject:(job OR internship)", max_results: int = 5) -> list:
    creds = get_gmail_service()
    service = build_resource_service(credentials=creds)
    toolkit = GmailToolkit(api_resource=service)
    tools = toolkit.get_tools()
    
    search_tool = next(t for t in tools if "search" in t.name.lower())
    results = search_tool.invoke({"query": query, "max_results": max_results})
    
    if not results:
        return []
    
    return results