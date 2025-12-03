import smtplib
from email.mime.text import MIMEText
import os
from dotenv import load_dotenv

load_dotenv()

def test_email():
    msg = MIMEText("Test email from Bitcoin AI Agent")
    msg['Subject'] = "Test Email"
    msg['From'] = os.getenv('SMTP_FROM')
    msg['To'] = "mythra.rajasekar@gmail.com"
    
    try:
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(os.getenv('SMTP_USER'), os.getenv('SMTP_PASS'))
        server.send_message(msg)
        server.quit()
        print("✓ Email sent successfully")
        return True
    except Exception as e:
        print(f"✗ Email failed: {e}")
        return False

if __name__ == "__main__":
    test_email()