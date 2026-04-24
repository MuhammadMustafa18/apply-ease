import base64
from googleapiclient.discovery import build
from gmail_fetch import get_gmail_service

def fetch_latest_email(query: str = "subject:(job OR internship) from:indeed") -> dict | None:
    """
    Fetch most recent email from Indeed (sender contains 'indeed') with job/internship subject.
    """
    print("[DEBUG] fetch_latest_email called")
    print(f"[DEBUG] Query: {query}")
    
    try:
        print("[DEBUG] Getting Gmail service...")
        creds = get_gmail_service()
        service = build('gmail', 'v1', credentials=creds)
        print("[DEBUG] Gmail service created successfully")
    except Exception as e:
        print(f"[ERROR] Failed to get Gmail service: {e}")
        return None

    try:
        print("[DEBUG] Calling users().messages().list()...")
        results = service.users().messages().list(userId='me', q=query, maxResults=1).execute()
        print(f"[DEBUG] List API response keys: {results.keys()}")
        msgs = results.get('messages', [])
        print(f"[DEBUG] Number of messages found: {len(msgs)}")
        
        if not msgs:
            print("[DEBUG] No messages found, returning None")
            return None
    except Exception as e:
        print(f"[ERROR] Failed to list messages: {e}")
        return None

    try:
        msg_id = msgs[0]['id']
        print(f"[DEBUG] Fetching full message with id: {msg_id}")
        msg = service.users().messages().get(userId='me', id=msg_id, format='full').execute()
        print("[DEBUG] Full message retrieved")
    except Exception as e:
        print(f"[ERROR] Failed to get message: {e}")
        return None

    try:
        print("[DEBUG] Extracting headers...")
        headers = {h['name']: h['value'] for h in msg['payload']['headers']}
        sender = headers.get('From', '')
        subject = headers.get('Subject', '')
        date = headers.get('Date', '')
        print(f"[DEBUG] Sender: {sender}")
        print(f"[DEBUG] Subject: {subject}")
        print(f"[DEBUG] Date: {date}")
    except Exception as e:
        print(f"[ERROR] Failed to extract headers: {e}")
        return None

    # Extra safety: ensure sender contains 'indeed' (case-insensitive)
    if 'indeed' not in sender.lower():
        print(f"[WARNING] Sender '{sender}' does not contain 'indeed', skipping email.")
        return None
    print("[DEBUG] Sender contains 'indeed' - OK")

    # Decode body
    try:
        print("[DEBUG] Decoding email body...")
        body = ""
        if 'parts' in msg['payload']:
            print("[DEBUG] Message has parts, looking for text/plain part")
            for part in msg['payload']['parts']:
                if part['mimeType'] == 'text/plain':
                    data = part['body'].get('data', '')
                    if data:
                        body = base64.urlsafe_b64decode(data).decode('utf-8')
                        print(f"[DEBUG] Body decoded from text/plain part, length: {len(body)}")
                    else:
                        print("[DEBUG] text/plain part found but no data")
                    break
            else:
                print("[DEBUG] No text/plain part found")
        elif msg['payload']['body'].get('data'):
            print("[DEBUG] Message has direct body data")
            data = msg['payload']['body']['data']
            body = base64.urlsafe_b64decode(data).decode('utf-8')
            print(f"[DEBUG] Body decoded from direct data, length: {len(body)}")
        else:
            print("[DEBUG] No body data found")
    except Exception as e:
        print(f"[ERROR] Failed to decode body: {e}")
        return None

    result = {
        'id': msg['id'],
        'subject': subject,
        'sender': sender,
        'date': date,
        'body': body,
        'snippet': msg.get('snippet', '')
    }
    print("[DEBUG] Returning email dict successfully")
    return result