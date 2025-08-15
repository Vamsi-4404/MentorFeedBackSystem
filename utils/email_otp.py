import smtplib
import random
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.message import EmailMessage

# Replace with your Gmail credentials
SENDER_EMAIL = "feedbacksystem55@gmail.com"
SENDER_PASSWORD = "pdxa zmyh hena rzrl"

def generate_otp():
    return str(random.randint(100000, 999999))

def send_otp_email(recipient_email, otp):
    subject = "OTP Verification - Mentor Feedback System"
    body = f"Your OTP for verification is: {otp}"
    send_email(recipient_email, subject, body)

def send_student_confirmation(student_email, faculty_name):
    try:
        msg = EmailMessage()
        msg['Subject'] = 'Feedback Submitted Successfully'
        msg['From'] = SENDER_EMAIL
        msg['To'] = student_email

        msg.set_content(f"""
        Dear Student,

        Thank you for submitting your feedback for {faculty_name}.
        Your response has been recorded successfully.

        Regards,
        Mentor Feedback System
        """)

        with smtplib.SMTP_SSL('smtp.gmail.com', 465) as smtp:
            smtp.login(SENDER_EMAIL, SENDER_PASSWORD)
            smtp.send_message(msg)

        print(f"✅ Confirmation email sent to student: {student_email}")
    except Exception as e:
        print(f"❌ Error sending confirmation email: {e}")

def send_mentor_summary(mentor_email, mentor_name, feedbacks):
    try:
        print(f"📊 Feedback count: {len(feedbacks)}")
        print(f"🧮 Calculating average rating for {mentor_name} ({mentor_email})")

        # Adjust the index based on your actual table structure.
        # This assumes q1 to q10 are at index positions 4 to 13
        ratings = []
        for row in feedbacks:
            try:
                scores = [int(score) for score in row[4:14]]
                ratings.extend(scores)
            except Exception as e:
                print(f"⚠️ Skipping row due to error: {e}")

        if ratings:
            avg_score = sum(ratings) / len(ratings)
            avg_percent = round(avg_score * 10, 2)
        else:
            avg_percent = 0

        # Compose the email
        subject = f"Feedback Summary for {mentor_name}"
        body = f"""
        Dear {mentor_name},

        Here is your feedback summary:

        Total feedbacks: {len(feedbacks)}
        Average Rating: {avg_percent}%

        Regards,
        Admin - Mentor Feedback System
        """

        # Send the email
        send_email(mentor_email, subject, body)
        print(f"✅ Email sent to {mentor_email}")

    except Exception as e:
        print(f"❌ Error sending summary email to mentor: {e}")
        
def send_email(to_email, subject, body):
    try:
        msg = MIMEMultipart()
        msg['From'] = SENDER_EMAIL
        msg['To'] = to_email
        msg['Subject'] = subject
        msg.attach(MIMEText(body, 'plain'))

        with smtplib.SMTP("smtp.gmail.com", 587) as server:
            server.starttls()
            server.login(SENDER_EMAIL, SENDER_PASSWORD)
            server.send_message(msg)

        print(f"✅ Email sent to {to_email}")
    except Exception as e:
        print(f"❌ Error sending email to {to_email}: {e}")
def generate_temp_password(length=8):
    chars = 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'
    return ''.join(random.choices(chars, k=length))

def send_forgot_password_email(user_email):
    temp_password = generate_temp_password()
    
    # In real apps, you'd update this temp password in your database here:
    # update_user_password_in_db(user_email, hash(temp_password))

    subject = "Temporary Password - Mentor Feedback System"
    body = f"""
    Dear User,

    You have requested to reset your password.

    Here is your temporary password: {temp_password}

    Please log in using this password and change it immediately.

    Regards,
    Mentor Feedback System
    """

    send_email(user_email, subject, body)
    print(f"✅ Temporary password sent to {user_email}")
