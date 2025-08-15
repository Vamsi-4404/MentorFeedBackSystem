from flask import Flask, render_template, request, redirect, session, url_for, flash
import sqlite3, random, smtplib
from utils.email_otp import send_otp_email, send_student_confirmation, send_mentor_summary
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import string


app = Flask(__name__)
app.secret_key = 'your_secret_key'

import hashlib

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

import sqlite3
import sqlite3
import random
import string
from werkzeug.security import generate_password_hash
from utils.email_service import send_email

# Connect to your SQLite database
def get_db_connection():
    return sqlite3.connect('database.db')

# Generate random temporary password
def generate_temp_password():
    import random
    return str(random.randint(100000, 999999))  # 6-digit numeric temporary password


# Forgot password logic
def send_forgot_password_email(email):
    try:
        temp_password = generate_temp_password()

        # Hash the password using werkzeug
        hashed_password = generate_password_hash(temp_password)

        conn = get_db_connection()
        cursor = conn.cursor()

        # Check if user exists
        cursor.execute("SELECT * FROM users WHERE email = ?", (email,))
        user = cursor.fetchone()

        if not user:
            print("❌ Email not registered.")
            return False

        # Update password in SQLite
        cursor.execute("UPDATE users SET password = ? WHERE email = ?", (hashed_password, email))
        conn.commit()

        # Send temporary password via email
        subject = "🔐 Password Reset - Mentor Feedback System"
        body = f"Your temporary password is: {temp_password}\n\nPlease log in and change your password immediately."
        send_email(email, subject, body)

        print(f"✅ Temporary password sent to: {email}")
        return True

    except Exception as e:
        print(f"❌ Error sending temporary password: {e}")
        return False

    finally:
        conn.close()

def init_db():
    conn = sqlite3.connect('database.db')
    cur = conn.cursor()

    # Step 1: Create tables
    cur.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        email TEXT UNIQUE,
        password TEXT,
        role TEXT,
        is_verified INTEGER,
        otp TEXT
    )''')

    cur.execute('''CREATE TABLE IF NOT EXISTS feedback (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_email TEXT,
        q1 INTEGER, q2 INTEGER, q3 INTEGER, q4 INTEGER, q5 INTEGER,
        q6 INTEGER, q7 INTEGER, q8 INTEGER, q9 INTEGER, q10 INTEGER
    )''')

    cur.execute('''CREATE TABLE IF NOT EXISTS faculty (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        email TEXT UNIQUE,
        photo TEXT,
        course TEXT,
        experience TEXT,
        expertise TEXT
    )''')

    # Step 2: Check and add 'faculty_email' column if it does not exist
    cur.execute("PRAGMA table_info(feedback)")
    columns = [column[1] for column in cur.fetchall()]
    if 'faculty_email' not in columns:

        cur.execute("ALTER TABLE feedback ADD COLUMN faculty_email TEXT")
        conn.commit()
        print("✅ 'faculty_email' column added.")
    else:
        print("✅ 'faculty_email' already exists.")


    if 'faculty_name' not in columns:
        cur.execute("ALTER TABLE feedback ADD COLUMN faculty_name TEXT")
        conn.commit()
        print("✅ 'faculty_name' column added.")
    else:
        print("✅ 'faculty_name' already exists.")
 
        cur.execute("UPDATE feedback SET submitted_at = datetime('now') WHERE submitted_at IS NULL")
        conn.commit()
        print("✅ Existing feedback rows updated with current datetime.")

    if 'submitted_at' not in columns:
        cur.execute("ALTER TABLE feedback ADD COLUMN submitted_at DATETIME DEFAULT CURRENT_TIMESTAMP")
        print("✅ 'submitted_at' column added.")

    # Update any NULL submitted_at entries with current time
    cur.execute("UPDATE feedback SET submitted_at = datetime('now') WHERE submitted_at IS NULL")
    print("✅ Updated empty submitted_at values with current local time.")
    

    
    faculty_list = [
        ("Dr. Raju", "rajkumarreddy860@gmail.com", "photos/asha.jpg", "CSE", "10 years", "AI, ML"),
        ("Prof. Bharat", "bharat@college.edu", "photos/bharat.jpg", "ECE", "8 years", "Signal Processing"),
        ("Dr. Chitra", "chitra@college.edu", "photos/chitra.jpg", "IT", "5 years", "Web Dev, Python"),
        ("Mr. Dinesh", "dinesh@college.edu", "photos/dinesh.jpg", "MECH", "7 years", "CAD/CAM"),
        ("Ganji Phani Mukundha", "phanimukundaganji@gmail.com", "photos/esha.jpg", "CSE", "10 years", "Java Developer")
    ]

    for faculty in faculty_list:
        try:
            cur.execute('''INSERT INTO faculty (name, email, photo, course, experience, expertise)
                           VALUES (?, ?, ?, ?, ?, ?)''', faculty)
        except sqlite3.IntegrityError:
            pass  # Skip if already inserted

    conn.commit()
    conn.close()
    print("✅ Database initialized and default faculty inserted.")

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = generate_password_hash(request.form['password'])
        role = request.form['role']
        otp = str(random.randint(100000, 999999))

        conn = sqlite3.connect('database.db')
        cur = conn.cursor()

        try:
            # ❗️Check if admin already exists
            if role == 'admin':
                cur.execute("SELECT * FROM users WHERE role = 'admin'")
                existing_admin = cur.fetchone()
                if existing_admin:
                    flash("An admin account already exists. Only one admin is allowed.", "error")
                    return render_template('register.html')

            # Check if email is already used
            cur.execute("SELECT * FROM users WHERE email = ?", (email,))
            if cur.fetchone():
                flash("Email already registered.", "error")
                return render_template('register.html')

            # Insert new user
            cur.execute('''
                INSERT INTO users (name, email, password, role, is_verified, otp)
                VALUES (?, ?, ?, ?, 0, ?)
            ''', (name, email, password, role, otp))
            conn.commit()

            send_otp_email(email, otp)
            session['email'] = email
            session['role'] = role
            return redirect(url_for('verify_otp'))

        finally:
            conn.close()

    return render_template('register.html')


@app.route('/verify_otp', methods=['GET', 'POST'])
def verify_otp():
    if request.method == 'POST':
        user_otp = request.form['otp']
        email = session.get('email')

        conn = sqlite3.connect('database.db')
        cur = conn.cursor()
        cur.execute('SELECT otp FROM users WHERE email = ?', (email,))
        actual_otp = cur.fetchone()[0]

        if user_otp == actual_otp:
            cur.execute('UPDATE users SET is_verified = 1 WHERE email = ?', (email,))
            conn.commit()
            return redirect(url_for('login'))
        else:
            flash("Invalid OTP.")
        conn.close()
    return render_template('verify_otp.html')

from flask import Flask, render_template, request, redirect, session, url_for, flash
import sqlite3
from werkzeug.security import check_password_hash

# ========== LOGIN ROUTE ==========
@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]
        role = request.form["role"]

        conn = sqlite3.connect("database.db")
        cur = conn.cursor()
        cur.execute("SELECT * FROM users WHERE email = ? AND role = ?", (email, role))
        user = cur.fetchone()
        conn.close()

        if user:
            if check_password_hash(user[3], password):
                session["user_id"] = user[0]
                session["user_name"] = user[1]
                session["email"] = user[2]
                session["role"] = user[4]
                print(f"Login success for {email} as {role}")
                return redirect(url_for("student_dashboard" if role == "student" else "admin_dashboard"))
            else:
                print("Password incorrect")
                error = "Incorrect password"
        else:
            print("User not found")
            error = "Invalid credentials"
    
    return render_template("login.html", error=error)

@app.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        email = request.form['email']
        temp_password = generate_temp_password()
        hashed_password = generate_password_hash(temp_password)

        # Update password in database
        conn = sqlite3.connect('database.db')
        cur = conn.cursor()
        cur.execute("UPDATE users SET password = ? WHERE email = ?", (hashed_password, email))
        conn.commit()
        conn.close()

        # Send temporary password via email
        subject = "Temporary Password - Mentor Feedback System"
        body = f"Your temporary password is: {temp_password}\nPlease log in and change your password immediately."

        try:
            send_email(email, subject, body)
            flash("✅ Temporary password sent to your email.", "success")
        except Exception as e:
            flash(f"❌ Failed to send email: {e}", "error")

        return redirect(url_for('forgot_password'))

    return render_template('forgot_password.html')


@app.route("/student_dashboard")
def student_dashboard():
    if 'user_id' not in session or session.get('role') != 'student':
        return redirect(url_for('login'))

    user_id = session['user_id']

    # Fetch student name from database
    conn = sqlite3.connect('database.db')
    cur = conn.cursor()
    cur.execute("SELECT name FROM users WHERE id = ?", (user_id,))
    row = cur.fetchone()
    conn.close()

    if row:
        student_name = row[0]
    else:
        student_name = "Student"

    return render_template("student_dashboard.html", student_name=student_name)
    return redirect(url_for('login'))
    return render_template("student_dashboard.html")




@app.route('/admin_dashboard')
def admin_dashboard():
    if 'email' not in session:
        return redirect(url_for('login'))

    conn = sqlite3.connect('database.db')
    cur = conn.cursor()

    # Confirm this user is admin
    cur.execute("SELECT role FROM users WHERE email = ?", (session['email'],))
    result = cur.fetchone()
    if not result or result[0] != 'admin':
        conn.close()
        return "Unauthorized Access", 403

    # Get all faculty info
    cur.execute("SELECT name, email, photo, course, experience, expertise FROM faculty")
    faculty_data = cur.fetchall()

    # Fetch average feedback and total responses for each faculty
    faculty_feedback = []
    for faculty in faculty_data:
        name, email, photo, course, experience, expertise = faculty

        cur.execute("""
              SELECT COUNT(*) as total, 
                   AVG(q1 + q2 + q3 + q4 + q5 + q6 + q7 + q8 + q9 + q10) / 50.0 * 100 as average_rating
            FROM feedback
            WHERE faculty_email = ?
        """, (email,))
        data = cur.fetchone()

        total_feedbacks = data[0] if data and data[0] else 0
        avg_percent = round(data[1], 2) if data and data[1] else 0.0

        faculty_feedback.append({
            'name': name,
            'email': email,
            'photo': photo,
            'course': course,
            'experience': experience,
            'expertise': expertise,
            'total_feedbacks': total_feedbacks,
            'average_percent': avg_percent
        })

    conn.close()
    return render_template('admin_dashboard.html', faculty_feedback=faculty_feedback)


@app.route('/faculty_info')
def faculty_info():
    conn = sqlite3.connect('database.db')
    cur = conn.cursor()
    cur.execute('SELECT * FROM faculty')
    faculty_data = cur.fetchall()
    conn.close()
    return render_template('faculty_info.html', faculty=faculty_data)

@app.route('/give_feedback/<faculty_email>', methods=['GET', 'POST'])
def give_feedback(faculty_email):
    if request.method == 'POST':
        scores = [int(request.form[f'q{i}']) for i in range(1, 11)]
        conn = sqlite3.connect('database.db')
        cur = conn.cursor()
        cur.execute('INSERT INTO feedback (student_email, faculty_email, q1, q2, q3, q4, q5, q6, q7, q8, q9, q10) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)',
                    (session['email'], faculty_email, *scores))
        conn.commit()
        conn.close()
        send_student_confirmation(session['email'], faculty_email)
        return redirect(url_for('thank_you'))
    return render_template('feedback.html', faculty_email=faculty_email)

@app.route('/submit_feedback', methods=['POST'])
def submit_feedback():
    if 'user' not in session:
        return redirect('/login')

    student_email = session['user']
    conn = sqlite3.connect('database.db')
    cur = conn.cursor()

    # Fetch student name from users table using email
    cur.execute("SELECT name FROM users WHERE email = ?", (student_email,))
    result = cur.fetchone()
    student_name = result[0] if result else "Anonymous"

    # Get form data
    faculty_email = request.form['faculty_email']
    q1 = int(request.form['q1'])
    q2 = int(request.form['q2'])
    q3 = int(request.form['q3'])
    q4 = int(request.form['q4'])
    q5 = int(request.form['q5'])
    q6 = int(request.form['q6'])
    q7 = int(request.form['q7'])
    q8 = int(request.form['q8'])
    q9 = int(request.form['q9'])
    q10 = int(request.form['q10'])
    comment = request.form.get('comment')
    from datetime import datetime
    now = datetime.now().strftime("%Y-%m-%d")




    # Insert feedback
    cur.execute('''
        INSERT INTO feedback (
            student_name, student_email, faculty_email,
            q1, q2, q3, q4, q5, q6, q7, q8, q9, q10, submitted_at, comment
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        student_name, student_email, faculty_email,
        q1, q2, q3, q4, q5, q6, q7, q8, q9, q10, now , comment
    ))
    conn.commit()
    conn.close()

    # Send confirmation email (optional)
    send_student_confirmation(student_email, faculty_email)

    return render_template('thankyou.html')



@app.route('/thankyou')
def thank_you():
    return render_template('thankyou.html')

@app.route('/feedback_history')
def feedback_history():
    conn = sqlite3.connect('database.db')
    conn.row_factory = sqlite3.Row  # 🧠 Important to access columns by name
    cur = conn.cursor()

    cur.execute('SELECT * FROM feedback WHERE student_email = ?', (session['email'],))
    data = cur.fetchall()
    conn.close()
    return render_template('feedback_history.html', feedback=data)

from flask import redirect, url_for, flash
from utils.email_otp import send_mentor_summary

@app.route('/send_summary/<faculty_email>', methods=['POST'])
def send_summary(faculty_email):
    print(f"📩 Requested summary for: {faculty_email}")
    
    conn = sqlite3.connect('database.db')
    cur = conn.cursor()

    # Get mentor info
    cur.execute("SELECT name, email FROM faculty WHERE email = ?", (faculty_email,))
    mentor = cur.fetchone()
    if not mentor:
        flash("Mentor not found.", "error")
        conn.close()
        return redirect(url_for('admin_dashboard'))

    mentor_name, mentor_email = mentor
    print(f"👤 Mentor found: {mentor_name} - {mentor_email}")

    # ✅ Get only question scores (q1 to q10)
    cur.execute("SELECT q1, q2, q3, q4, q5, q6, q7, q8, q9, q10 FROM feedback WHERE faculty_email = ?", (mentor_email,))
    feedbacks = cur.fetchall()

    if not feedbacks:
        flash("No feedbacks found for this mentor.", "error")
        conn.close()
        return redirect(url_for('admin_dashboard'))

    # ✅ Calculate average percentage score
    total = 0
    count = 0
    for feedback in feedbacks:
        total += sum(feedback)
        count += len(feedback)

    average = (total / count) * 20 if count > 0 else 0  # Convert 1–5 scale to percentage
    print(f"📊 Calculated Average: {average:.2f}%")

    # ✅ Send summary email
    subject = "Mentor Feedback Summary"
    body = f"""Dear {mentor_name},

We have received feedback for your sessions.

Average Rating: {average:.2f}%

Thank you for your efforts and continued support!

Regards,
Mentor Feedback System
"""
    try:
        send_email(mentor_email, subject, body)
        flash(f"📧 Summary sent to {mentor_name}.", "success")
    except Exception as e:
        flash(f"❌ Failed to send summary email: {e}", "error")

    conn.close()
    return redirect(url_for('admin_dashboard'))




@app.route('/logout')
def logout():
    role = session.get('role', 'User')
    session.clear()
    flash(f"{role} logged out successfully.", "info")
    return redirect(url_for('login'))

if __name__ == '__main__':
    init_db()
    app.run(debug=True)
