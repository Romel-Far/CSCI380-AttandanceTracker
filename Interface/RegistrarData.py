import mysql.connector

from DatabaseConnection import get_connection, hash_password


def search_people(role_type, search_text=""):
    conn = get_connection()
    if not conn or not conn.is_connected():
        return []
    term = f"%{search_text.strip()}%"
    cur = conn.cursor(dictionary=True)
    try:
        if role_type == "Students":
            cur.execute(
                """SELECT student_id AS id, student_name AS name, student_email AS email, grade_level AS extra
                   FROM Students WHERE CAST(student_id AS CHAR) LIKE %s
                   OR student_name LIKE %s OR student_email LIKE %s ORDER BY student_name""",
                (term, term, term),
            )
        else:
            cur.execute(
                """SELECT professor_id AS id, professor_name AS name, professor_email AS email, department AS extra
                   FROM Professors WHERE CAST(professor_id AS CHAR) LIKE %s
                   OR professor_name LIKE %s OR professor_email LIKE %s ORDER BY professor_name""",
                (term, term, term),
            )
        return cur.fetchall()
    finally:
        cur.close()


def get_all_professors():
    conn = get_connection()
    if not conn or not conn.is_connected():
        return []
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute("SELECT professor_id, professor_name, department FROM Professors ORDER BY professor_name")
        return cur.fetchall()
    finally:
        cur.close()


def get_all_classes():
    conn = get_connection()
    if not conn or not conn.is_connected():
        return []
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute(
            """SELECT c.class_id, c.class_name, c.class_level, c.size,
                      COALESCE(p.professor_name, 'Unassigned') AS professor_name
               FROM Classes c LEFT JOIN Professors p ON p.professor_id = c.professor_id
               ORDER BY c.class_name"""
        )
        return cur.fetchall()
    finally:
        cur.close()


def get_student_enrollments(student_id):
    conn = get_connection()
    if not conn or not conn.is_connected():
        return []
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute(
            """SELECT c.class_id, c.class_name, c.class_level,
                      COALESCE(p.professor_name, 'Unassigned') AS professor_name
               FROM StudentClasses sc
               JOIN Classes c ON c.class_id = sc.class_id
               LEFT JOIN Professors p ON p.professor_id = c.professor_id
               WHERE sc.student_id = %s ORDER BY c.class_name""",
            (student_id,),
        )
        return cur.fetchall()
    finally:
        cur.close()


def enroll_student(student_id, class_id):
    conn = get_connection()
    if not conn or not conn.is_connected():
        return False, "Database not connected."
    cur = conn.cursor()
    try:
        cur.execute("INSERT INTO StudentClasses (student_id, class_id) VALUES (%s, %s)", (student_id, class_id))
        conn.commit()
        return True, "Student enrolled."
    except mysql.connector.Error as err:
        return False, f"Could not enroll: {err}"
    finally:
        cur.close()


def unenroll_student(student_id, class_id):
    conn = get_connection()
    if not conn or not conn.is_connected():
        return False, "Database not connected."
    cur = conn.cursor()
    try:
        cur.execute("DELETE FROM StudentClasses WHERE student_id = %s AND class_id = %s", (student_id, class_id))
        conn.commit()
        return True, "Student removed from class."
    except mysql.connector.Error as err:
        return False, f"Could not remove: {err}"
    finally:
        cur.close()


def create_class(name, level, size, professor_id):
    clean = name.strip()
    if not clean:
        return False, "Enter a class name."
    conn = get_connection()
    if not conn or not conn.is_connected():
        return False, "Database not connected."
    cur = conn.cursor()
    try:
        cur.execute(
            "INSERT INTO Classes (class_name, class_level, size, professor_id) VALUES (%s, %s, %s, %s)",
            (clean, level, size, professor_id),
        )
        conn.commit()
        return True, f"Created class '{clean}'."
    except mysql.connector.Error as err:
        return False, f"Could not create class: {err}"
    finally:
        cur.close()


def create_student_account(name, email, grade_level, password):
    if not name.strip() or not email.strip() or not password:
        return False, "Fill in name, email, and password."
    conn = get_connection()
    if not conn or not conn.is_connected():
        return False, "Database not connected."
    cur = conn.cursor()
    try:
        cur.execute("SELECT COALESCE(MAX(student_id), 0) + 1 FROM Students")
        next_id = int(cur.fetchone()[0])
        hashed = hash_password(password)
        cur.execute(
            """INSERT INTO Students (student_id, student_name, student_email, student_password, grade_level, Accommodation, is_attending)
               VALUES (%s, %s, %s, %s, %s, FALSE, TRUE)""",
            (next_id, name.strip(), email.strip(), hashed, grade_level),
        )
        conn.commit()
        return True, f"Added student #{next_id}: {name.strip()}"
    except mysql.connector.Error as err:
        return False, f"Could not add student: {err}"
    finally:
        cur.close()


def create_professor_account(name, email, department, password):
    if not name.strip() or not email.strip() or not password:
        return False, "Fill in name, email, and password."
    conn = get_connection()
    if not conn or not conn.is_connected():
        return False, "Database not connected."
    cur = conn.cursor()
    try:
        cur.execute("SELECT COALESCE(MAX(professor_id), 0) + 1 FROM Professors")
        next_id = int(cur.fetchone()[0])
        hashed = hash_password(password)
        cur.execute(
            """INSERT INTO Professors (professor_id, professor_name, professor_email, professor_password, department, is_teaching)
               VALUES (%s, %s, %s, %s, %s, TRUE)""",
            (next_id, name.strip(), email.strip(), hashed, department.strip() or "General"),
        )
        conn.commit()
        return True, f"Added professor #{next_id}: {name.strip()}"
    except mysql.connector.Error as err:
        return False, f"Could not add professor: {err}"
    finally:
        cur.close()
