from flask import Flask, request, redirect, jsonify, render_template_string
import sqlite3
import os

app = Flask(__name__)

# Save the database beside this Python file.
DATABASE = os.path.join(os.path.dirname(__file__), "database.db")


def connect_to_database():
    """Open a connection to the SQLite database."""
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    return connection


def create_table():
    """Create the students table when the program runs for the first time."""
    with connect_to_database() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS students (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                marks INTEGER NOT NULL
            )
            """
        )


def get_all_students():
    """Get every student from the database."""
    with connect_to_database() as connection:
        students = connection.execute(
            "SELECT id, name, marks FROM students ORDER BY id"
        ).fetchall()
    return [dict(student) for student in students]


def add_student(name, marks):
    """Save one student's name and marks."""
    with connect_to_database() as connection:
        cursor = connection.execute(
            "INSERT INTO students (name, marks) VALUES (?, ?)",
            (name, marks)
        )
        return cursor.lastrowid


def delete_student(student_id):
    """Delete a student using their database ID."""
    with connect_to_database() as connection:
        cursor = connection.execute(
            "DELETE FROM students WHERE id = ?",
            (student_id,)
        )
        return cursor.rowcount > 0


def update_student_marks(student_id, marks):
    """Change the marks of an existing student."""
    with connect_to_database() as connection:
        cursor = connection.execute(
            "UPDATE students SET marks = ? WHERE id = ?",
            (marks, student_id)
        )
        return cursor.rowcount > 0


def get_total_marks(students):
    """Add the marks of all students."""
    total = 0
    for student in students:
        total = total + student["marks"]
    return total


def get_grade(marks):
    """Return a grade based on the student's marks."""
    if marks >= 90:
        return "A"
    elif marks >= 75:
        return "B"
    elif marks >= 60:
        return "C"
    else:
        return "D"


def get_topper(students):
    """Find the student who has the highest marks."""
    if len(students) == 0:
        return None

    highest_student = students[0]
    for student in students:
        if student["marks"] > highest_student["marks"]:
            highest_student = student
    return highest_student


# HTML page shown in the browser.
PAGE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Marks Analyzer</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            background: #f2f5f8;
            color: #222;
            max-width: 750px;
            margin: 30px auto;
            padding: 15px;
        }
        .card {
            background: white;
            padding: 20px;
            margin-bottom: 18px;
            border-radius: 10px;
        }
        input, button {
            padding: 10px;
            margin: 5px 3px 5px 0;
        }
        button {
            background: #24345c;
            color: white;
            border: none;
            border-radius: 5px;
            cursor: pointer;
        }
        .grade {
            background: #e8eef8;
            padding: 4px 8px;
            border-radius: 5px;
        }
        .delete {
            margin-left: 10px;
            text-decoration: none;
        }
    </style>
</head>
<body>
    <div class="card">
        <h1>Marks Analyzer</h1>
        <form method="POST" action="/add">
            <input type="text" name="name" placeholder="Student name" required>
            <input type="number" name="marks" placeholder="Marks" required>
            <button type="submit">Add Student</button>
        </form>
    </div>

    <div class="card">
        <h2>Student List</h2>
        {% if students %}
            <ul>
            {% for student in students %}
                <li>
                    {{ student.name }} - {{ student.marks }} marks
                    <span class="grade">Grade {{ get_grade(student.marks) }}</span>
                    <a class="delete" href="/delete/{{ student.id }}">Delete</a>
                </li>
            {% endfor %}
            </ul>
        {% else %}
            <p>No students added yet.</p>
        {% endif %}
    </div>

    <div class="card">
        <h2>Class Results</h2>
        <p>Total marks: <strong>{{ total }}</strong></p>
        <p>Average marks: <strong>{{ average }}</strong></p>
        {% if topper %}
            <h3>Topper: {{ topper.name }} ({{ topper.marks }} marks)</h3>
        {% endif %}
    </div>

    <div class="card">
        <a href="/reset">Clear all students</a>
        <p>Students API: <a href="/api/students">/api/students</a></p>
    </div>

    <footer>Marks Analyzer - Python Workshop Project</footer>
</body>
</html>
"""


@app.route("/")
def home():
    students = get_all_students()
    total = get_total_marks(students)

    if len(students) > 0:
        average = round(total / len(students), 2)
    else:
        average = 0

    topper = get_topper(students)

    return render_template_string(
        PAGE,
        students=students,
        total=total,
        average=average,
        topper=topper,
        get_grade=get_grade
    )


@app.route("/add", methods=["POST"])
def add():
    name = request.form.get("name", "").strip()
    marks_text = request.form.get("marks", "")

    if name == "":
        return "Please enter the student's name.", 400

    try:
        marks = int(marks_text)
    except ValueError:
        return "Please enter marks as a whole number.", 400

    add_student(name, marks)
    return redirect("/")


@app.route("/delete/<int:student_id>")
def delete(student_id):
    delete_student(student_id)
    return redirect("/")


@app.route("/reset")
def reset():
    with connect_to_database() as connection:
        connection.execute("DELETE FROM students")
    return redirect("/")


# API routes allow another program to read or change student records.
@app.route("/api/students", methods=["GET"])
def api_get_students():
    return jsonify(get_all_students())


@app.route("/api/students", methods=["POST"])
def api_add_student():
    data = request.get_json(silent=True) or request.form
    name = str(data.get("name", "")).strip()

    try:
        marks = int(data.get("marks", ""))
    except (TypeError, ValueError):
        return jsonify({"error": "Marks must be a whole number."}), 400

    if name == "":
        return jsonify({"error": "Student name is required."}), 400

    student_id = add_student(name, marks)
    return jsonify({"id": student_id, "name": name, "marks": marks}), 201


@app.route("/api/students/<int:student_id>", methods=["PUT"])
def api_update_student(student_id):
    data = request.get_json(silent=True) or request.form

    try:
        marks = int(data.get("marks", ""))
    except (TypeError, ValueError):
        return jsonify({"error": "Marks must be a whole number."}), 400

    if not update_student_marks(student_id, marks):
        return jsonify({"error": "Student not found."}), 404

    return jsonify({"id": student_id, "marks": marks})


@app.route("/api/students/<int:student_id>", methods=["DELETE"])
def api_delete_student(student_id):
    students = get_all_students()
    student_to_delete = None

    for student in students:
        if student["id"] == student_id:
            student_to_delete = student
            break

    if student_to_delete is None:
        return jsonify({"error": "Student not found."}), 404

    delete_student(student_id)
    return jsonify({"deleted": student_to_delete["name"]})


create_table()

if __name__ == "__main__":
    print("Open http://localhost:5000 in your browser.")
    app.run(port=5000, debug=False)
