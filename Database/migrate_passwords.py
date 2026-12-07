import os
import mysql.connector
from argon2 import PasswordHasher
from dotenv import load_dotenv

load_dotenv()
hasher = PasswordHasher()
DEFAULT_STUDENT_PW = "StudentDemo123!"


def hash_table_passwords(cursor, table, id_col, pw_col, default_pw=None):
    # grab existing passwords and hash any that are still plaintext
    cursor.execute(f"SELECT {id_col}, {pw_col} FROM {table}")
    count = 0
    for row_id, pw in cursor.fetchall():
        if pw and pw.startswith("$argon2"):
            continue
        raw = pw if pw else default_pw
        if not raw:
            continue
        hashed = hasher.hash(raw)
        cursor.execute(f"UPDATE {table} SET {pw_col} = %s WHERE {id_col} = %s", (hashed, row_id))
        count += 1
    return count


def main():
    conn = mysql.connector.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "3306")),
        user=os.getenv("DB_USER", "attendance_app"),
        password=os.getenv("DB_PASSWORD", ""),
        database=os.getenv("DB_NAME", "Attandance_Tracker"),
    )
    cur = conn.cursor()
    try:
        s_count = hash_table_passwords(cur, "Students", "student_id", "student_password", DEFAULT_STUDENT_PW)
        p_count = hash_table_passwords(cur, "Professors", "professor_id", "professor_password")
        r_count = hash_table_passwords(cur, "Registrar", "registrar_id", "registrar_password")
        conn.commit()
        print(f"Done hashing! Students: {s_count}, Professors: {p_count}, Registrar: {r_count}")
    finally:
        cur.close()
        conn.close()


if __name__ == "__main__":
    main()
