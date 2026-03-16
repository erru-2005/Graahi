import smtplib
import imaplib
import email
import os
from dotenv import load_dotenv
from email.mime.text import MIMEText

# Load .env variables
load_dotenv()

EMAIL_USER = os.getenv("EMAIL_USER")
EMAIL_PASS = os.getenv("EMAIL_PASS")


# ---------------- SEND EMAIL ----------------
def send_email(receiver):
    subject = "Test Email"
    body = "Hello! This is a test email from Python."

    msg = MIMEText(body)
    msg["Subject"] = subject
    msg["From"] = EMAIL_USER
    msg["To"] = receiver

    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(EMAIL_USER, EMAIL_PASS)
            server.send_message(msg)

        print("✅ Email Sent Successfully")

    except Exception as e:
        print("❌ Send Error:", e)


# ---------------- RECEIVE EMAIL ----------------
def receive_email():
    try:
        mail = imaplib.IMAP4_SSL("imap.gmail.com")
        mail.login(EMAIL_USER, EMAIL_PASS)

        mail.select("inbox")

        status, messages = mail.search(None, "ALL")
        email_ids = messages[0].split()

        print("\n📩 Last 5 Emails:\n")

        for e_id in email_ids[-5:]:
            status, msg_data = mail.fetch(e_id, "(RFC822)")
            raw_email = msg_data[0][1]

            msg = email.message_from_bytes(raw_email)

            print("From:", msg["From"])
            print("Subject:", msg["Subject"])
            print("-" * 40)

        mail.logout()

    except Exception as e:
        print("❌ Receive Error:", e)


# ---------------- RUN ----------------
if __name__ == "__main__":
    send_email("u05bb23s0072@bbhegdecollege.com")   # change receiver email
    receive_email()
