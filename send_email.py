import os
import smtplib
from email.message import EmailMessage

from dotenv import load_dotenv

load_dotenv()

def send_mail(recipient_email: str, subject: str, body: str) -> str:
    sender_email = os.getenv("SMTP_EMAIL")
    sender_password = os.getenv("SMTP_APP_PASSWORD")

    if not sender_email or not sender_password:
        return "Email not sent: SMTP_EMAIL or SMTP_APP_PASSWORD is missing in .env."

    message = EmailMessage()
    message.set_content(body)
    message["Subject"] = subject
    message["From"] = sender_email
    message["To"] = recipient_email

    try:
        with smtplib.SMTP("smtp.gmail.com", 587, timeout=30) as server:
            server.ehlo()
            server.starttls()
            server.ehlo()
            server.login(sender_email, sender_password)
            server.send_message(message)
        return f"Email sent successfully to {recipient_email}."
    except Exception as exc:
        return f"Failed to send email: {exc}"
