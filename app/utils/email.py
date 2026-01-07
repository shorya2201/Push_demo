def send_email(to_email: str, subject: str, body: str):
    # In production, use SendGrid/AWS SES here.
    # For Day 4-6, we print to console to simulate sending.
    print(
        f"--- [MOCK EMAIL] ---\nTo: {to_email}\nSubject: {subject}\nBody: {body}\n--------------------"
    )
    return True
