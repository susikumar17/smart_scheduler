from flask import Flask, render_template, request, jsonify, redirect, session
from flask_mail import Mail, Message
from twilio.rest import Client
import sqlite3
import datetime
from datetime import date

app = Flask(__name__)
app.secret_key = "smart_scheduler_secret"

# ---------------- EMAIL CONFIG ----------------

app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = 'kumarsusi716@gmail.com'
app.config['MAIL_PASSWORD'] = 'vapv mahg oroa zwog'

mail = Mail(app)

def send_email(email, doctor, date, slot):

    msg = Message(
        subject="Appointment Confirmation",
        sender=app.config['MAIL_USERNAME'],
        recipients=[email]
    )

    msg.body = f"""
Appointment Confirmed!

Doctor: {doctor}
Date: {date}
Time: {slot}
Place: Trichy

Thank you.
"""

    mail.send(msg)

# ---------------- SMS FUNCTION ----------------

TWILIO_SID = "your_twilio_sid"
TWILIO_AUTH = "your_twilio_auth_token"
TWILIO_PHONE = "+1234567890"

sms_client = Client(TWILIO_SID, TWILIO_AUTH)

def send_sms(phone, doctor, date, slot):

    try:

        sms_client.messages.create(

            body=f"""
Appointment Confirmed!

Doctor: {doctor}
Date: {date}
Time: {slot}
""",

            from_=TWILIO_PHONE,
            to=phone

        )

    except:
        print("SMS Failed")

# ---------------- DOCTOR LIST ----------------

doctors_list = [
    "Dr. Ammugovindhan - Cardiologist",
    "Dr. Priya - Dermatologist",
    "Dr. Arjun - Neurologist",
    "Dr. Ajith - Pediatrician",
    "Dr. Karthik - Orthopedic",
    "Dr. Anitha - Gynecologist",
    "Dr. Vijay - ENT",
    "Dr. Divya - Dentist",
    "Dr. Raja - Psychiatrist",
    "Dr. Lavanya - General Physician"
]

# ---------------- DATABASE ----------------

def init_db():

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        email TEXT UNIQUE,
        password TEXT,
        role TEXT DEFAULT 'user'
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS doctors(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS appointments(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_name TEXT,
        doctor_name TEXT,
        slot TEXT,
        date TEXT
    )
    """)

    cursor.execute("SELECT COUNT(*) FROM doctors")

    if cursor.fetchone()[0] == 0:

        for doc in doctors_list:

            cursor.execute(
                "INSERT INTO doctors(name) VALUES(?)",
                (doc,)
            )

    cursor.execute(
        "SELECT * FROM users WHERE email='admin@gmail.com'"
    )

    if not cursor.fetchone():

        cursor.execute(
            "INSERT INTO users(name,email,password,role) VALUES(?,?,?,?)",
            ("Admin","admin@gmail.com","admin123","admin")
        )

    conn.commit()
    conn.close()

# ---------------- ROOT ----------------

@app.route("/")
def root():
    return redirect("/login")

# ---------------- REGISTER ----------------

@app.route("/register", methods=["GET","POST"])
def register():

    if request.method == "POST":

        conn = sqlite3.connect("database.db")
        cursor = conn.cursor()

        email = request.form["email"]

        cursor.execute(
            "SELECT * FROM users WHERE email=?",
            (email,)
        )

        if cursor.fetchone():

            conn.close()
            return "Email already registered"

        cursor.execute(
            "INSERT INTO users(name,email,password) VALUES(?,?,?)",
            (
                request.form["name"],
                email,
                request.form["password"]
            )
        )

        conn.commit()
        conn.close()

        return redirect("/login")

    return render_template("register.html")

# ---------------- LOGIN ----------------

@app.route("/login", methods=["GET","POST"])
def login():

    if request.method == "POST":

        conn = sqlite3.connect("database.db")
        cursor = conn.cursor()

        email = request.form["email"]
        password = request.form["password"]

        cursor.execute(
            "SELECT name, role, password, email FROM users WHERE email=?",
            (email,)
        )

        user = cursor.fetchone()
        conn.close()

        if user and user[2] == password:

            session["user"] = user[0]
            session["role"] = user[1]
            session["email"] = user[3]

            if user[1] == "admin":
                return redirect("/admin")

            return redirect("/home")

        return "Invalid Login"

    return render_template("login.html")

@app.route("/forgot", methods=["GET","POST"])
def forgot():

    if request.method == "POST":

        email = request.form["email"]
        new_password = request.form["password"]

        conn = sqlite3.connect("database.db")
        cursor = conn.cursor()

        cursor.execute("""
        SELECT * FROM users
        WHERE email=?
        """,(email,))

        user = cursor.fetchone()

        if user:

            cursor.execute("""
            UPDATE users
            SET password=?
            WHERE email=?
            """,(new_password,email))

            conn.commit()
            conn.close()

            return redirect("/login")

        else:

            conn.close()
            return "Email not found ❌"

    return render_template("forgot.html")

# ---------------- LOGOUT ----------------

@app.route("/logout")
def logout():

    session.clear()
    return redirect("/login")

# ---------------- HOME ----------------

@app.route("/home")
def home():

    if "user" not in session:
        return redirect("/login")

    if session.get("role") == "admin":
        return redirect("/admin")

    return render_template(
        "index.html",
        user=session["user"]
    )
    
@app.route("/appointments")
def appointments_page():

    if "user" not in session:
        return redirect("/login")

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute("""
    SELECT id,
           user_name,
           doctor_name,
           date,
           slot
    FROM appointments
    WHERE user_name=?
    ORDER BY date DESC
    """,(session["user"],))

    appointments = cursor.fetchall()

    conn.close()

    return render_template(
        "appointments.html",
        appointments=appointments
    )
    
@app.route("/calendar")
def calendar_page():

    if "user" not in session:
        return redirect("/login")

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute("""
    SELECT date
    FROM appointments
    WHERE user_name=?
    """,(session["user"],))

    dates = cursor.fetchall()

    conn.close()

    return render_template(
        "calendar.html",
        dates=dates
    )
    
@app.route("/get_calendar_events")
def get_calendar_events():

    if "user" not in session:
        return jsonify([])

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute("""
    SELECT id,
           doctor_name,
           slot,
           date
    FROM appointments
    WHERE user_name=?
    """,(session["user"],))

    data = cursor.fetchall()

    conn.close()

    events = []

    colors = [
        "#4e73df",
        "#1cc88a",
        "#36b9cc",
        "#f6c23e",
        "#e74a3b"
    ]

    for i,row in enumerate(data):

        event_id = row[0]
        doctor = row[1]
        slot = row[2]
        date = row[3]

        color = colors[i % len(colors)]

        events.append({

            "id": event_id,

            "title": f"{doctor} ({slot})",

            "start": date,

            "color": color

        })

    return jsonify(events)

@app.route("/reschedule_appointment", methods=["POST"])
def reschedule_appointment():

    data = request.json

    appointment_id = data["id"]
    new_date = data["date"]

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute("""
    UPDATE appointments
    SET date=?
    WHERE id=?
    """,(new_date,appointment_id))

    conn.commit()
    conn.close()

    return jsonify({
        "message":"Appointment rescheduled successfully"
    })
    
@app.route("/admin_calendar")
def admin_calendar():

    if session.get("role") != "admin":
        return redirect("/login")

    return render_template("admin_calendar.html")

@app.route("/get_admin_calendar_events")
def get_admin_calendar_events():

    if session.get("role") != "admin":
        return jsonify([])

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute("""
    SELECT id,
           user_name,
           doctor_name,
           slot,
           date
    FROM appointments
    """)

    data = cursor.fetchall()

    conn.close()

    events = []

    for row in data:

        events.append({

            "id": row[0],

            "title": f"{row[1]} - {row[2]} ({row[3]})",

            "start": row[4]

        })

    return jsonify(events)

# ---------------- ADMIN ----------------

@app.route("/admin")
def admin():

    if "user" not in session:
        return redirect("/login")

    if session.get("role") != "admin":
        return redirect("/home")

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute("""
    SELECT id,
           user_name,
           doctor_name,
           slot,
           date
    FROM appointments
    ORDER BY date DESC
    """)

    appointments = cursor.fetchall()

    conn.close()

    return render_template(
        "admin.html",
        appointments=appointments
    )
    

# ---------------- CANCEL ----------------

@app.route("/cancel/<int:appointment_id>")
def cancel(appointment_id):

    if session.get("role") != "admin":
        return redirect("/home")

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute(
        "DELETE FROM appointments WHERE id=?",
        (appointment_id,)
    )

    conn.commit()
    conn.close()

    return redirect("/admin")

# ---------------- DOCTOR LIST ----------------

@app.route("/doctors")
def doctors():

    if session.get("role") != "admin":
        return redirect("/home")

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    cursor.execute("""
    SELECT id,name FROM doctors
    """)

    doctors = cursor.fetchall()

    conn.close()

    return render_template(
        "doctors.html",
        doctors=doctors
    )

# ---------------- CHAT ----------------

@app.route("/chat", methods=["POST"])
def chat():

    user_message = request.json["message"].strip().lower()

    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()

    user = session.get("user")

    # ✅ Greeting message (UPDATED)

    if user_message in ["hi", "hii", "hello", "hey"]:

        return jsonify({
            "response":
            f"""
👋 Hello {user}!

Welcome to Smart Scheduler AI 🤖

Click below to begin booking.
""",
            "slots": ["start"]   # shows Start button
        })

    # ✅ Start booking

    if user_message == "start":

        cursor.execute("SELECT id,name FROM doctors")

        doctors = cursor.fetchall()

        return jsonify({
            "response":"Select doctor",
            "doctors":doctors
        })

    # ✅ Doctor selection

    cursor.execute("SELECT name FROM doctors")

    doctor_names = [d[0].lower() for d in cursor.fetchall()]

    if user_message in doctor_names:

        session["doctor"] = user_message

        today = date.today()

        dates = []

        for i in range(7):

            d = today + datetime.timedelta(days=i)

            dates.append(d.strftime("%Y-%m-%d"))

        return jsonify({
            "response":"Select date",
            "dates":dates
        })

    # ✅ Date selection

    try:

        datetime.datetime.strptime(user_message,"%Y-%m-%d")

        session["date"] = user_message

        return jsonify({
            "response":"Select time",
            "slots":[
                "09:00 AM",
                "12:00 PM",
                "02:00 PM",
                "06:00 PM"
            ]
        })

    except:
        pass

    # ✅ Validation

    if "doctor" not in session or "date" not in session:

        return jsonify({
            "response":"Type start again"
        })

    doctor = session["doctor"]
    slot = user_message
    date_selected = session["date"]

    # ✅ Check existing booking

    cursor.execute("""
    SELECT * FROM appointments
    WHERE doctor_name=? AND slot=? AND date=?
    """,(doctor,slot,date_selected))

    if cursor.fetchone():

        return jsonify({
            "response":"Slot already booked"
        })

    # ✅ Insert booking

    cursor.execute("""
    INSERT INTO appointments
    (user_name,doctor_name,slot,date)
    VALUES(?,?,?,?)
    """,(user,doctor,slot,date_selected))

    conn.commit()

    # ✅ Email sending

    if "email" in session:

        send_email(
            session["email"],
            doctor,
            date_selected,
            slot
        )

    conn.close()

    # ✅ Final confirmation

    return jsonify({
        "response":
        f"✅ Appointment booked with {doctor} on {date_selected} at {slot}"
    })

# ---------------- RUN ----------------

if __name__ == "__main__":

    init_db()
    app.run(debug=True)