import base64
from googleapiclient.discovery import build
from gmail_fetch import get_gmail_service
from groq_fallback import GROQ_FAST_FALLBACK_MODELS, invoke_with_fallback

def is_job_alert_email(subject: str, body: str) -> bool:
    """
    Use LLM to determine if this is a real job alert/opportunity email.
    Excludes: application confirmations, thank you emails, etc.
    """
    import os

    prompt = f"""
You are checking if an Indeed email is a JOB ALERT that contains real job postings to apply to.

ACCEPT these types of emails:
- Job alerts with specific job titles (e.g. "WordPress Developer at Alif Voyage")
- "X new jobs" notifications from Indeed
- Job alert notifications with multiple listings
- Internship opportunities from Indeed

REJECT only these:
- Application confirmation emails ("Your application for X was sent")
- Interview confirmation or thank you emails
- Indeed promotional/marketing emails without job listings

Reply with ONLY one word: "yes" if it contains job opportunities, "no" if it's only an application confirmation or irrelevant email.

Subject: {subject}

Body (first 600 chars): {body[:600]}
"""
    try:
        resp = invoke_with_fallback(prompt, GROQ_FAST_FALLBACK_MODELS, temperature=0.1)
        answer = resp.content.strip().lower()
        # Accept common yes/no variations
        is_yes = answer in ('yes', 'yes.', 'yes!', 'yes ', 'y')
        is_no = answer in ('no', 'no.', 'no!', 'no ', 'n')
        if not is_yes and not is_no:
            # Try partial match
            print(f"[DEBUG] LLM returned ambiguous answer: {answer!r}")
            return 'yes' in answer
        return is_yes
    except Exception as e:
        print(f"[ERROR] LLM check failed: {e}")
        return True  # Default to accepting if LLM fails

def fetch_latest_email(query: str = 'subject:(job OR internship OR "new job") from:indeed -thank -applied -submit -congratulations -sorry') -> dict | None:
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
        results = service.users().messages().list(userId='me', q=query, maxResults=10).execute()
        print(f"[DEBUG] List API response keys: {results.keys()}")
        msgs = results.get('messages', [])
        print(f"[DEBUG] Number of messages found: {len(msgs)}")

        if not msgs:
            print("[DEBUG] No messages found, returning None")
            return None
    except Exception as e:
        print(f"[ERROR] Failed to list messages: {e}")
        return None

    # Try each email until we find a valid job alert
    for msg_info in msgs:
        try:
            msg_id = msg_info['id']
            print(f"[DEBUG] Fetching full message with id: {msg_id}")
            msg = service.users().messages().get(userId='me', id=msg_id, format='full').execute()
            print("[DEBUG] Full message retrieved")
        except Exception as e:
            print(f"[ERROR] Failed to get message: {e}")
            continue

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
            continue

        # Extra safety: ensure sender contains 'indeed' (case-insensitive)
        if 'indeed' not in sender.lower():
            print(f"[WARNING] Sender '{sender}' does not contain 'indeed', skipping email.")
            continue
        print("[DEBUG] Sender contains 'indeed' - OK")

        # Decode body — prefer HTML for clean link extraction, fall back to plain text
        body = ""
        html_body = ""
        try:
            print("[DEBUG] Decoding email body...")
            if 'parts' in msg['payload']:
                print("[DEBUG] Message has parts, looking for text/plain and text/html")
                for part in msg['payload']['parts']:
                    data = part['body'].get('data', '')
                    if not data:
                        continue
                    if part['mimeType'] == 'text/plain' and not body:
                        body = base64.urlsafe_b64decode(data).decode('utf-8')
                        print(f"[DEBUG] Body decoded from text/plain, length: {len(body)}")
                    elif part['mimeType'] == 'text/html' and not html_body:
                        html_body = base64.urlsafe_b64decode(data).decode('utf-8')
                        print(f"[DEBUG] HTML decoded from text/html, length: {len(html_body)}")
                if not body:
                    print("[DEBUG] No text/plain part found")
                if not html_body:
                    print("[DEBUG] No text/html part found")
            elif msg['payload']['body'].get('data'):
                print("[DEBUG] Message has direct body data")
                data = msg['payload']['body']['data']
                body = base64.urlsafe_b64decode(data).decode('utf-8')
                print(f"[DEBUG] Body decoded from direct data, length: {len(body)}")
            else:
                print("[DEBUG] No body data found")
        except Exception as e:
            print(f"[ERROR] Failed to decode body: {e}")
            continue

        # LLM check: verify this is a real job alert (not an application confirmation)
        print("[DEBUG] Running LLM check to verify this is a job alert...")
        if not is_job_alert_email(subject, body):
            print("[DEBUG] Email rejected by LLM - not a job alert/opportunity, trying next...")
            continue
        print("[DEBUG] Email verified as job alert - OK")

        result = {
            'id': msg['id'],
            'subject': subject,
            'sender': sender,
            'date': date,
            'body': body,
            'html_body': html_body,
            'snippet': msg.get('snippet', '')
        }
        print("[DEBUG] Returning email dict successfully")
        return result

    # No valid job alert found after checking all emails
    print("[DEBUG] No valid job alert email found")
    return None
