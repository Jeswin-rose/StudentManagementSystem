
import os
import sqlite3
from flask import (
    Flask, render_template, request,
    redirect, url_for, flash
)

app = Flask(__name__)

app.secret_key = os.environ.get(
    "SECRET_KEY", "studenthub-demo-secret-key"
)

# Database location
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(BASE_DIR, "students.db")


# ---------------- DATABASE CONNECTION ----------------

def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


# ---------------- CREATE DATABASE TABLE ----------------

def initialize_database():
    conn = get_db_connection()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            phone TEXT,
            course TEXT NOT NULL,
            department TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.commit()
    conn.close()


# ---------------- DASHBOARD ----------------

@app.route("/")
def home():
    conn = get_db_connection()

    total_students = conn.execute(
        "SELECT COUNT(*) FROM students"
    ).fetchone()[0]

    total_courses = conn.execute(
        "SELECT COUNT(DISTINCT course) FROM students"
    ).fetchone()[0]

    total_departments = conn.execute(
        "SELECT COUNT(DISTINCT department) FROM students"
    ).fetchone()[0]

    search = request.args.get("search", "").strip()

    if search:
        students = conn.execute("""
            SELECT * FROM students
            WHERE name LIKE ?
            OR student_id LIKE ?
            OR course LIKE ?
            OR department LIKE ?
            ORDER BY id DESC
        """, (
            f"%{search}%",
            f"%{search}%",
            f"%{search}%",
            f"%{search}%"
        )).fetchall()
    else:
        students = conn.execute("""
            SELECT * FROM students
            ORDER BY id DESC
        """).fetchall()

    conn.close()

    return render_template(
        "index.html",
        students=students,
        total_students=total_students,
        total_courses=total_courses,
        total_departments=total_departments,
        search=search
    )


# ---------------- ADD STUDENT ----------------

@app.route("/add", methods=["GET", "POST"])
def add_student():

    if request.method == "POST":

        student_id = request.form.get("student_id", "").strip()
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        phone = request.form.get("phone", "").strip()
        course = request.form.get("course", "").strip()
        department = request.form.get("department", "").strip()

        if not all([student_id, name, email, course, department]):
            flash("Please fill in all required fields.", "error")
            return render_template("form.html", student=None)

        conn = get_db_connection()

        try:
            conn.execute("""
                INSERT INTO students
                (student_id, name, email, phone, course, department)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                student_id, name, email,
                phone, course, department
            ))

            conn.commit()
            flash("Student added successfully!", "success")

        except sqlite3.IntegrityError:
            flash("This Student ID already exists. Please use another ID.", "error")

        finally:
            conn.close()

        return redirect(url_for("home"))

    return render_template("form.html", student=None)


# ---------------- EDIT STUDENT ----------------

@app.route("/edit/<int:id>", methods=["GET", "POST"])
def edit_student(id):

    conn = get_db_connection()

    student = conn.execute(
        "SELECT * FROM students WHERE id = ?", (id,)
    ).fetchone()

    if student is None:
        conn.close()
        flash("Student not found.", "error")
        return redirect(url_for("home"))

    if request.method == "POST":

        student_id = request.form.get("student_id", "").strip()
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        phone = request.form.get("phone", "").strip()
        course = request.form.get("course", "").strip()
        department = request.form.get("department", "").strip()

        if not all([student_id, name, email, course, department]):
            flash("Please fill in all required fields.", "error")
            conn.close()
            return render_template("form.html", student=student)

        try:
            conn.execute("""
                UPDATE students
                SET student_id = ?,
                    name = ?,
                    email = ?,
                    phone = ?,
                    course = ?,
                    department = ?
                WHERE id = ?
            """, (
                student_id, name, email,
                phone, course, department, id
            ))

            conn.commit()
            flash("Student updated successfully!", "success")

        except sqlite3.IntegrityError:
            flash("This Student ID is already used by another student.", "error")

        finally:
            conn.close()

        return redirect(url_for("home"))

    conn.close()
    return render_template("form.html", student=student)


# ---------------- DELETE STUDENT ----------------

@app.route("/delete/<int:id>", methods=["POST"])
def delete_student(id):

    conn = get_db_connection()

    conn.execute(
        "DELETE FROM students WHERE id = ?", (id,)
    )

    conn.commit()
    conn.close()

    flash("Student deleted successfully!", "success")

    return redirect(url_for("home"))


# ---------------- START APPLICATION ----------------

initialize_database()

if __name__ == "__main__":
    app.run(debug=True)
