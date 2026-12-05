import mysql.connector
from datetime import datetime

# teammate code: db connection
connection = None

def connect():
    global connection
    try:
        connection = mysql.connector.connect(
            host="localhost",
            user="root",
            password="database28",
            database="Attandance_Tracker"
        )
    except mysql.connector.Error as e:
        print("Database connection error:", e)


def get_connection():
    global connection
    if connection is None or not connection.is_connected():
        connect()
    return connection 


def check_credentials(username, password, role):
    """Check credentials against the selected account table."""
    role_fields = {
        "Student": ("Students", "username", "student_password"),
        "Professor": ("Professors", "username", "professor_password"),
        "Admin": ("Registrar", "username", "registrar_password"),
    }
    fields = role_fields.get(role)
    if not fields:
        return False
    table, username_column, password_column = fields
    conn = get_connection()
    if not conn or not conn.is_connected():
        return False
    cursor = conn.cursor()
    try:
        query = f"SELECT 1 FROM {table} WHERE {username_column} = %s AND {password_column} = %s LIMIT 1"
        cursor.execute(query, (username, password))
        return cursor.fetchone() is not None
    finally:
        cursor.close()


# saves check ins to db or memory list if offline
session_attendance_list = []

def record_attendance(student_id, student_name=""):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    entry = {
        "student_id": student_id,
        "student_name": student_name if student_name else f"Student #{student_id}",
        "time": now,
        "status": "Present"
    }
    session_attendance_list.append(entry)

    # connect here twin
    conn = get_connection()
    if conn and conn.is_connected():
        try:
            cursor = conn.cursor()
            sql = "INSERT INTO Attandance (student_id, student_confirmation, professor_confirmation) VALUES (%s, TRUE, TRUE)"
            cursor.execute(sql, (student_id,))
            conn.commit()
        except Exception as err:
            print("db insert error:", err)

    return entry
