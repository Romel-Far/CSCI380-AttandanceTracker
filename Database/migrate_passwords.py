import os
import bcrypt
import mysql.connector
from dotenv import load_dotenv

load_dotenv()

# default demo passwords used when resetting or migrating accounts
DEMO_PASSWORDS = {
    "Students": "StudentDemo123!",
    "Professors": "DemoPass123!",
    "Registrar": "RegistrarDemo123!",
}


def hash_pw(plain_text):
    return bcrypt.hashpw(plain_text.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def migrate_table(cursor, table, id_col, pw_col, default_pw):
    # re-hash any non-bcrypt passwords (plaintext or old argon2) into bcrypt
    cursor.execute(f"SELECT {id_col}, {pw_col} FROM {table}")
    updated = 0
    for row_id, current in cursor.fetchall():
        if current and current.startswith("$2"):
            continue
        raw = default_pw if (not current or current.startswith("$argon2")) else current
        hashed = hash_pw(raw)
        cursor.execute(f"UPDATE {table} SET {pw_col} = %s WHERE {id_col} = %s", (hashed, row_id))
        updated += 1
    return updated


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
        s_cnt = migrate_table(cur, "Students", "student_id", "student_password", DEMO_PASSWORDS["Students"])
        p_cnt = migrate_table(cur, "Professors", "professor_id", "professor_password", DEMO_PASSWORDS["Professors"])
        r_cnt = migrate_table(cur, "Registrar", "registrar_id", "registrar_password", DEMO_PASSWORDS["Registrar"])
        conn.commit()
        print(f"BCrypt hashed -> Students: {s_cnt}, Professors: {p_cnt}, Registrar: {r_cnt}")
    finally:
        cur.close()
        conn.close()


if __name__ == "__main__":
    main()
