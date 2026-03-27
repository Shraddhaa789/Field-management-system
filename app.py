from flask import Flask, render_template, request, redirect, session
import psycopg2
import os
from werkzeug.utils import secure_filename   # ✅ IMPORTANT

app = Flask(__name__)
app.secret_key = "secret123"

UPLOAD_FOLDER = "static/uploads"
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# DB CONNECTION
conn = psycopg2.connect(
    dbname="employee_management_db",
    user="postgres",
    password="pass123",
    host="localhost",
    port="5432"
)

# ---------------- LOGIN ----------------
@app.route("/")
def login():
    return render_template("login.html")


@app.route("/login", methods=["POST"])
def handle_login():
    email = request.form["email"]
    password = request.form["password"]

    cur = conn.cursor()
    cur.execute("SELECT * FROM users WHERE email=%s AND password=%s", (email, password))
    user = cur.fetchone()

    if user:
        session["user"] = user[1]
        session["role"] = user[4]

        if user[4] == "admin":
            return redirect("/admin")
        else:
            return redirect("/employee")

    return "Invalid Credentials"


# ---------------- REGISTER ----------------
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]
        role = request.form["role"]

        cur = conn.cursor()
        try:
            cur.execute(
                "INSERT INTO users (name, email, password, role) VALUES (%s, %s, %s, %s)",
                (name, email, password, role)
            )
            conn.commit()
        except:
            return "Email already exists!"

        return redirect("/")

    return render_template("register.html")


# ---------------- ADMIN DASHBOARD ----------------
@app.route("/admin")
def admin_dashboard():
    if session.get("role") == "admin":
        cur = conn.cursor()

        cur.execute("SELECT COUNT(*) FROM tasks")
        total = cur.fetchone()[0]

        cur.execute("SELECT COUNT(*) FROM tasks WHERE status='Pending'")
        pending = cur.fetchone()[0]

        cur.execute("SELECT COUNT(*) FROM tasks WHERE status='Completed'")
        completed = cur.fetchone()[0]

        return render_template("admin_dashboard.html",
                               total=total,
                               pending=pending,
                               completed=completed)

    return redirect("/")



@app.route("/all_tasks")
def all_tasks():
    if session.get("role") == "admin":

        cur = conn.cursor()

        cur.execute("""
            SELECT id, title, assigned_to, priority, status, created_at
            FROM tasks
            ORDER BY created_at DESC
        """)

        tasks = cur.fetchall()

        return render_template("all_tasks.html", tasks=tasks)

    return redirect("/")


# ---------------- ASSIGN TASK ----------------
@app.route("/assign_task", methods=["GET", "POST"])
def assign_task():
    if session.get("role") == "admin":
        cur = conn.cursor()

        cur.execute("SELECT name FROM users WHERE role='employee'")
        employees = cur.fetchall()

        if request.method == "POST":
            title = request.form["title"]
            description = request.form["description"]
            assigned_to = request.form["assigned_to"]
            priority = request.form["priority"]

            cur.execute(
                """INSERT INTO tasks 
                (title, description, assigned_to, priority, status, created_at) 
                VALUES (%s,%s,%s,%s,%s,CURRENT_TIMESTAMP)""",
                (title, description, assigned_to, priority, "Pending")
            )
            conn.commit()

        cur.execute("SELECT COUNT(*) FROM tasks")
        total = cur.fetchone()[0]

        cur.execute("SELECT COUNT(*) FROM tasks WHERE status='Pending'")
        pending = cur.fetchone()[0]

        cur.execute("SELECT COUNT(*) FROM tasks WHERE status='Completed'")
        completed = cur.fetchone()[0]

        cur.execute("SELECT COUNT(*) FROM tasks WHERE status='In Progress'")
        in_progress = cur.fetchone()[0]

        return render_template(
            "assign_task.html",
            employees=employees,
            total=total,
            pending=pending,
            completed=completed,
            in_progress=in_progress
        )

    return redirect("/")


# ---------------- EMPLOYEE DASHBOARD ----------------
@app.route("/employee")
def employee_dashboard():
    if session.get("role") == "employee":
        cur = conn.cursor()

        cur.execute("""
            SELECT id, title, description, assigned_to, status, priority, proof 
            FROM tasks 
            WHERE assigned_to=%s
        """, (session['user'],))

        tasks = cur.fetchall()

        pending = len([t for t in tasks if t[4] == "Pending"])
        in_progress = len([t for t in tasks if t[4] == "In Progress"])
        completed = len([t for t in tasks if t[4] == "Completed"])

        return render_template(
            "employee_dashboard.html",
            tasks=tasks,
            pending=pending,
            in_progress=in_progress,
            completed=completed
        )

    return redirect("/")


# ---------------- UPDATE STATUS ----------------
@app.route("/update_status/<int:id>", methods=["POST"])
def update_status(id):
    status = request.form["status"]

    cur = conn.cursor()
    cur.execute("UPDATE tasks SET status=%s WHERE id=%s", (status, id))
    conn.commit()

    return redirect("/employee")


# ================== ✅ FIXED UPLOAD ROUTE ==================
@app.route("/upload_proof/<int:id>", methods=["POST"])
def upload_proof(id):

    if 'file' not in request.files:
        return "No file uploaded"

    file = request.files['file']

    if file.filename == "":
        return "No selected file"

    filename = secure_filename(file.filename)

    file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)

    file.save(file_path)

    cur = conn.cursor()
    cur.execute("UPDATE tasks SET proof=%s WHERE id=%s", (filename, id))
    conn.commit()

    return redirect("/employee")


# ---------------- VIEW UPLOADS ----------------
@app.route("/upload_proof")
def view_uploads():
    if session.get("role") == "employee":
        cur = conn.cursor()

        cur.execute("""
            SELECT id, title, proof 
            FROM tasks 
            WHERE assigned_to=%s AND proof IS NOT NULL
        """, (session['user'],))

        files = cur.fetchall()

        return render_template("upload_proof.html", files=files)

    return redirect("/")


# ---------------- LOGOUT ----------------
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")


if __name__ == "__main__":
    app.run(debug=True)