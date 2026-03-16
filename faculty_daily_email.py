import smtplib
import os
import json
from datetime import datetime
from dotenv import load_dotenv
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
import logging

# Load .env variables
load_dotenv()

EMAIL_USER = os.getenv("EMAIL_USER")
EMAIL_PASS = os.getenv("EMAIL_PASS")

# Setup Logging
LOG_DIR = "database/logs"
os.makedirs(LOG_DIR, exist_ok=True)
logging.basicConfig(
    filename=os.path.join(LOG_DIR, "email_reports.log"),
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

def format_time(iso_str):
    if not iso_str:
        return "---"
    try:
        dt = datetime.fromisoformat(iso_str)
        return dt.strftime("%I:%M %p")
    except:
        return iso_str

def send_email(receiver_email, subject, html_content, text_content=""):
    """Base function to send email"""
    if not receiver_email:
        return False
        
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = f"Graahi Attendance <{EMAIL_USER}>"
    msg["To"] = receiver_email

    part1 = MIMEText(text_content, "plain")
    part2 = MIMEText(html_content, "html")
    msg.attach(part1)
    msg.attach(part2)

    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(EMAIL_USER, EMAIL_PASS)
            server.send_message(msg)
        return True
    except Exception as e:
        logging.error(f"Failed to send email to {receiver_email}: {e}")
        return False

def get_report_template(faculty_name, date_str, table_rows, note=""):
    """Standard professional template for individual reports"""
    return f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <style>
            body {{ font-family: 'Segoe UI', Arial, sans-serif; background-color: #ffffff; margin: 0; padding: 0; color: #202124; }}
            .container {{ max-width: 600px; margin: 0 auto; padding: 20px; border: 1px solid #e0e0e0; border-radius: 8px; }}
            .header {{ text-align: center; padding-bottom: 20px; border-bottom: 2px solid #1a73e8; }}
            .college-name {{ font-size: 18px; font-weight: bold; color: #1a202c; margin: 0; text-transform: uppercase; }}
            .software-name {{ font-size: 24px; color: #1a73e8; margin: 5px 0; font-weight: 800; }}
            .slogan {{ font-size: 11px; color: #5f6368; letter-spacing: 1.5px; font-weight: 600; margin: 0; }}
            .content {{ padding: 25px 0; }}
            .faculty-info {{ margin-bottom: 20px; }}
            .faculty-name {{ font-size: 20px; font-weight: 600; color: #202124; }}
            .report-date {{ color: #5f6368; font-size: 14px; }}
            .note {{ background: #fff8e1; border-left: 4px solid #ffc107; padding: 12px; margin-top: 20px; font-size: 13px; color: #7a5a00; }}
            table {{ width: 100%; border-collapse: collapse; margin-top: 15px; font-size: 14px; }}
            th {{ text-align: left; background-color: #f8f9fa; padding: 12px; color: #5f6368; font-weight: 600; text-transform: uppercase; }}
            .footer {{ margin-top: 30px; padding-top: 15px; border-top: 1px solid #eee; text-align: center; font-size: 11px; color: #9aa0a6; }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <p class="college-name">Dr. B. B. Hegde First Grade College, Kundapura</p>
                <div class="software-name">Graahi</div>
                <p class="slogan">"YOUR PRESENCE, OUR PRIORITY"</p>
            </div>
            <div class="content">
                <div class="faculty-info">
                    <div class="faculty-name">{faculty_name}</div>
                    <div class="report-date">Attendance Summary for {date_str}</div>
                </div>
                {table_rows}
                {f'<div class="note">{note}</div>' if note else ''}
            </div>
            <div class="footer">
                <p>© 2025 Graahi | Developed by Incubation Center | All Rights Reserved</p>
                <p>Generated automatically by Graahi AI Attendance System</p>
            </div>
        </div>
    </body>
    </html>
    """

def process_daily_reports():
    """Main logic to process and send all emails for the day"""
    today_str = datetime.now().strftime("%d-%m-%Y")
    display_date = datetime.now().strftime("%d %b %Y")
    
    # Files
    faculty_file = "database/Faculty_data.json"
    attendance_file = f"database/attendance/{today_str}.json"
    
    # 1. Check if attendance exists
    if not os.path.exists(attendance_file):
        logging.info(f"No attendance record for {today_str}. Skipping emails (Possible Holiday).")
        return
        
    with open(attendance_file, "r") as f:
        try:
            attendance_data = json.load(f)
        except:
            attendance_data = []
            
    if not attendance_data:
        logging.info(f"Attendance file empty for {today_str}. Skipping emails.")
        return

    # 2. Load Faculty Data
    if not os.path.exists(faculty_file):
        logging.error("Faculty data file not found!")
        return
        
    with open(faculty_file, "r") as f:
        faculty_data = json.load(f)

    # 3. Process Each Faculty
    absentees = []
    sent_count = 0
    
    for fac_id, info in faculty_data.items():
        email = info.get("email")
        if not email:
            logging.warning(f"Missing email for {fac_id} ({info.get('name')})")
            # Even if no email, they are still absent if they aren't in attendance
        
        # Get records for this faculty
        records = [r for r in attendance_data if r.get("student_id") == fac_id]
        
        if records:
            # PRESENT
            table_rows = """<table><thead><tr><th>#</th><th>In</th><th>Out</th></tr></thead><tbody>"""
            forgot_checkout = False
            for idx, r in enumerate(records, 1):
                cin = format_time(r.get('checkin'))
                cout = format_time(r.get('checkout'))
                if r.get('checkin') and not r.get('checkout'):
                    forgot_checkout = True
                
                table_rows += f"""
                <tr>
                    <td style="padding: 12px; border-bottom: 1px solid #eee;">{idx}</td>
                    <td style="padding: 12px; border-bottom: 1px solid #eee; color: #34a853;">{cin}</td>
                    <td style="padding: 12px; border-bottom: 1px solid #eee; color: #d93025;">{cout}</td>
                </tr>"""
            table_rows += "</tbody></table>"
            
            note = ""
            if forgot_checkout:
                note = "Note: Our records show a missing check-out for today. Please reach out to the management for attendance correctness."
            
            html = get_report_template(info['name'], display_date, table_rows, note)
            if send_email(email, f"Daily Attendance Report - {display_date}", html):
                sent_count += 1
        else:
            # ABSENT
            absentees.append({"id": fac_id, **info})
            
            # Check if we should ignore absent email for those who forgot checkout 
            # (User said: "if any faculty forgot to chck out then donot add for absent")
            # BUT they are only in 'records' if they checked in. If they checked in, they aren't absent.
            # So absentees are truly those with NO records.
            
            html = get_report_template(
                info['name'], 
                display_date, 
                "<div style='text-align:center; padding: 40px; color: #d93025; font-size: 1.2rem; font-weight: bold;'>Status: ABSENT</div>",
                "Note: You were marked absent in the Graahi system for today."
            )
            if send_email(email, f"Absent Alert - {display_date}", html):
                sent_count += 1

    # 4. Special Admin Summary (BBHCF001)
    admin_id = "BBHCF001"
    if admin_id in faculty_data:
        admin_email = faculty_data[admin_id].get("email")
        if admin_email:
            absent_rows = ""
            for a in absentees:
                absent_rows += f"""
                <tr>
                    <td style="padding: 10px; border-bottom: 1px solid #eee;">{a['id']}</td>
                    <td style="padding: 10px; border-bottom: 1px solid #eee;">{a['name']}</td>
                    <td style="padding: 10px; border-bottom: 1px solid #eee;">{a.get('department')}</td>
                    <td style="padding: 10px; border-bottom: 1px solid #eee;">{a.get('category')}</td>
                </tr>"""
            
            summary_html = f"""
            <!DOCTYPE html>
            <html>
            <body style="font-family: Arial; color: #333;">
                <h2 style="color: #1a73e8;">Daily Absentee Summary</h2>
                <p>Date: {display_date}</p>
                <table style="width:100%; border-collapse: collapse; margin-top: 20px;">
                    <thead style="background: #f1f3f4;">
                        <tr>
                            <th style="padding: 10px; text-align: left;">ID</th>
                            <th style="padding: 10px; text-align: left;">Name</th>
                            <th style="padding: 10px; text-align: left;">Department</th>
                            <th style="padding: 10px; text-align: left;">Category</th>
                        </tr>
                    </thead>
                    <tbody>{absent_rows}</tbody>
                </table>
                <p style="margin-top: 20px; font-size: 12px; color: #666;">Total Absentees: {len(absentees)}</p>
            </body>
            </html>
            """
            send_email(admin_email, f"Admin Summary: Absentees - {display_date}", summary_html)

    logging.info(f"Daily processing complete. Emails sent: {sent_count}. Absentees: {len(absentees)}")

if __name__ == "__main__":
    process_daily_reports()
