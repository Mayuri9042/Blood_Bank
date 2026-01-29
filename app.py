from flask import Flask, render_template, request, redirect, session, flash, jsonify
import mysql.connector
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "supersecret")

# Database connection
db = None
cursor = None

def init_db():
    global db, cursor
    if db is None or not db.is_connected():
        db = mysql.connector.connect(
            host=os.getenv("MYSQLHOST"),
            user=os.getenv("MYSQLUSER"),
            password=os.getenv("MYSQLPASSWORD"),
            database=os.getenv("MYSQLDATABASE"),
            port=int(os.getenv("MYSQLPORT", 3306))
        )
        cursor = db.cursor(dictionary=True)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INT AUTO_INCREMENT PRIMARY KEY,
            username VARCHAR(100),
            email VARCHAR(100),
            password VARCHAR(100)
        )
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS blood_requests (
            id INT AUTO_INCREMENT PRIMARY KEY,
            username VARCHAR(100),
            patient_name VARCHAR(100),
            blood_group VARCHAR(10),
            hospital VARCHAR(100),
            contact_number VARCHAR(20)
        )
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS donors (
            id INT AUTO_INCREMENT PRIMARY KEY,
            username VARCHAR(100),
            donor_name VARCHAR(100),
            blood_group VARCHAR(10),
            age INT,
            contact_number VARCHAR(20),
            city VARCHAR(100)
        )
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS contact_messages (
            id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(100),
            email VARCHAR(100),
            message TEXT
        )
        """)

        db.commit()

init_db()

# ---------------- HOME ----------------
@app.route("/")
def home():
    init_db()
    user = session.get("user")
    bookings = []
    donors = []
    if user:
        cursor.execute("SELECT * FROM blood_requests WHERE username=%s", (user,))
        bookings = cursor.fetchall()

        cursor.execute("SELECT * FROM donors WHERE username=%s", (user,))
        donors = cursor.fetchall()

    return render_template("index.html", user=user, bookings=bookings, donors=donors)

# ---------------- LOGIN ----------------
@app.route("/login", methods=["POST"])
def login():
    init_db()
    email = request.form.get("email")
    password = request.form.get("password")
    cursor.execute("SELECT * FROM users WHERE email=%s AND password=%s", (email, password))
    user = cursor.fetchone()
    if user:
        session["user"] = user["username"]
    return redirect("/")

# ---------------- REGISTER ----------------
@app.route("/register", methods=["POST"])
def register():
    init_db()
    username = request.form.get("username")
    email = request.form.get("email")
    password = request.form.get("password")
    cursor.execute("INSERT INTO users (username, email, password) VALUES (%s, %s, %s)",
                   (username, email, password))
    db.commit()
    return redirect("/")

# ---------------- LOGOUT ----------------
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

# ---------------- CONTACT ----------------
@app.route("/contact", methods=["POST"])
def contact():
    init_db()
    name = request.form.get("name")
    email = request.form.get("email")
    message = request.form.get("message")
    cursor.execute("INSERT INTO contact_messages (name, email, message) VALUES (%s, %s, %s)",
                   (name, email, message))
    db.commit()
    return redirect("/?success=1")

# ---------------- REQUEST BLOOD ----------------
@app.route("/book", methods=["POST"])
def book():
    if "user" not in session:
        return redirect("/")
    username = session["user"]
    patient_name = request.form["patient_name"]
    blood_group = request.form["blood_group"]
    hospital = request.form["hospital"]
    contact = request.form["contact_number"]
    cursor.execute("""
    INSERT INTO blood_requests (username, patient_name, blood_group, hospital, contact_number)
    VALUES (%s, %s, %s, %s, %s)
    """, (username, patient_name, blood_group, hospital, contact))
    db.commit()
    return redirect("/?success=1")

# ---------------- UPDATE REQUEST ----------------
@app.route("/update_booking/<int:id>", methods=["POST"])
def update_booking(id):
    if "user" not in session:
        return '', 403
    data = request.get_json()
    patient_name = data.get("patient_name")
    blood_group = data.get("blood_group")
    hospital = data.get("hospital")
    contact = data.get("contact_number")

    cursor.execute("""
    UPDATE blood_requests
    SET patient_name=%s, blood_group=%s, hospital=%s, contact_number=%s
    WHERE id=%s AND username=%s
    """, (patient_name, blood_group, hospital, contact, id, session["user"]))
    db.commit()
    return '', 204

# ---------------- DELETE REQUEST ----------------
@app.route("/delete_booking/<int:id>", methods=["POST"])
def delete_booking(id):
    if "user" not in session:
        return '', 403
    cursor.execute("DELETE FROM blood_requests WHERE id=%s AND username=%s",
                   (id, session["user"]))
    db.commit()
    return '', 204

# ---------------- DONATE BLOOD ----------------
@app.route("/donate", methods=["POST"])
def donate():
    if "user" not in session:
        return redirect("/")
    username = session["user"]
    donor_name = request.form["donor_name"]
    blood_group = request.form["blood_group"]
    age = request.form["age"]
    contact = request.form["contact_number"]
    city = request.form["city"]

    cursor.execute("""
    INSERT INTO donors (username, donor_name, blood_group, age, contact_number, city)
    VALUES (%s, %s, %s, %s, %s, %s)
    """, (username, donor_name, blood_group, age, contact, city))
    db.commit()
    return redirect("/?success=1")

# ---------------- UPDATE DONOR ----------------
@app.route("/update_donor/<int:id>", methods=["POST"])
def update_donor(id):
    if "user" not in session:
        return '', 403
    data = request.get_json()
    donor_name = data.get("donor_name")
    blood_group = data.get("blood_group")
    age = data.get("age")
    contact = data.get("contact_number")
    city = data.get("city")

    cursor.execute("""
    UPDATE donors
    SET donor_name=%s, blood_group=%s, age=%s, contact_number=%s, city=%s
    WHERE id=%s AND username=%s
    """, (donor_name, blood_group, age, contact, city, id, session["user"]))
    db.commit()
    return '', 204

# ---------------- DELETE DONOR ----------------
@app.route("/delete_donor/<int:id>", methods=["POST"])
def delete_donor(id):
    if "user" not in session:
        return '', 403
    cursor.execute("DELETE FROM donors WHERE id=%s AND username=%s",
                   (id, session["user"]))
    db.commit()
    return '', 204


if __name__ == "__main__":
    app.run(debug=True)
