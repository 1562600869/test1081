import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pottery.db")

VALID_DIRECTIONS = ("拉坯", "手捏", "泥板", "综合")
VALID_STATUSES = ("在籍", "暂停", "退出")


def validate_direction(direction):
    if direction not in VALID_DIRECTIONS:
        raise ValueError(f"学习方向必须是以下值之一: {', '.join(VALID_DIRECTIONS)}")


def validate_status(status):
    if status not in VALID_STATUSES:
        raise ValueError(f"状态必须是以下值之一: {', '.join(VALID_STATUSES)}")


SCHEMA = """
CREATE TABLE IF NOT EXISTS students (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    phone TEXT NOT NULL,
    direction TEXT NOT NULL CHECK(direction IN ('拉坯','手捏','泥板','综合')),
    status TEXT NOT NULL DEFAULT '在籍' CHECK(status IN ('在籍','暂停','退出')),
    created_at TEXT NOT NULL DEFAULT (datetime('now','localtime'))
);

CREATE TABLE IF NOT EXISTS courses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    datetime TEXT NOT NULL,
    teacher TEXT NOT NULL,
    max_students INTEGER NOT NULL DEFAULT 10,
    fee_cents INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now','localtime'))
);

CREATE TABLE IF NOT EXISTS enrollments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    course_id INTEGER NOT NULL,
    enrolled_at TEXT NOT NULL DEFAULT (datetime('now','localtime')),
    FOREIGN KEY (student_id) REFERENCES students(id),
    FOREIGN KEY (course_id) REFERENCES courses(id),
    UNIQUE(course_id, student_id)
);

CREATE TABLE IF NOT EXISTS checkins (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    course_id INTEGER NOT NULL,
    checked_in_at TEXT NOT NULL DEFAULT (datetime('now','localtime')),
    FOREIGN KEY (student_id) REFERENCES students(id),
    FOREIGN KEY (course_id) REFERENCES courses(id)
);

CREATE TABLE IF NOT EXISTS artworks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    image_url TEXT NOT NULL,
    created_date TEXT NOT NULL,
    submitted_at TEXT NOT NULL DEFAULT (datetime('now','localtime')),
    FOREIGN KEY (student_id) REFERENCES students(id)
);

CREATE INDEX IF NOT EXISTS idx_enrollments_course ON enrollments(course_id);
CREATE INDEX IF NOT EXISTS idx_enrollments_student ON enrollments(student_id);
CREATE INDEX IF NOT EXISTS idx_checkins_course ON checkins(course_id);
CREATE INDEX IF NOT EXISTS idx_artworks_student_date ON artworks(student_id, created_date);
"""


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_conn()
    conn.executescript(SCHEMA)
    conn.close()


def list_students(direction=None, status=None):
    conn = get_conn()
    sql = "SELECT * FROM students WHERE 1=1"
    params = []
    if direction:
        sql += " AND direction = ?"
        params.append(direction)
    if status:
        sql += " AND status = ?"
        params.append(status)
    sql += " ORDER BY id DESC"
    rows = conn.execute(sql, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_student(sid):
    conn = get_conn()
    row = conn.execute("SELECT * FROM students WHERE id = ?", (sid,)).fetchone()
    conn.close()
    return dict(row) if row else None


def create_student(name, phone, direction, status="在籍"):
    validate_direction(direction)
    validate_status(status)
    conn = get_conn()
    cur = conn.execute(
        "INSERT INTO students (name, phone, direction, status) VALUES (?, ?, ?, ?)",
        (name, phone, direction, status),
    )
    conn.commit()
    sid = cur.lastrowid
    student = dict(conn.execute("SELECT * FROM students WHERE id = ?", (sid,)).fetchone())
    conn.close()
    return student


def update_student(sid, **kwargs):
    if "direction" in kwargs and kwargs["direction"] is not None:
        validate_direction(kwargs["direction"])
    if "status" in kwargs and kwargs["status"] is not None:
        validate_status(kwargs["status"])
    conn = get_conn()
    fields = []
    params = []
    for k in ("name", "phone", "direction", "status"):
        if k in kwargs and kwargs[k] is not None:
            fields.append(f"{k} = ?")
            params.append(kwargs[k])
    if not fields:
        conn.close()
        return get_student(sid)
    params.append(sid)
    conn.execute(f"UPDATE students SET {', '.join(fields)} WHERE id = ?", params)
    conn.commit()
    student = dict(conn.execute("SELECT * FROM students WHERE id = ?", (sid,)).fetchone())
    conn.close()
    return student


def delete_student(sid):
    conn = get_conn()
    conn.execute("DELETE FROM students WHERE id = ?", (sid,))
    conn.commit()
    conn.close()


def list_courses():
    conn = get_conn()
    rows = conn.execute(
        """SELECT c.*, COUNT(e.id) as enrolled_count
           FROM courses c LEFT JOIN enrollments e ON c.id = e.course_id
           GROUP BY c.id ORDER BY c.datetime DESC"""
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_course(cid):
    conn = get_conn()
    row = conn.execute(
        """SELECT c.*, COUNT(e.id) as enrolled_count
           FROM courses c LEFT JOIN enrollments e ON c.id = e.course_id
           WHERE c.id = ? GROUP BY c.id""",
        (cid,),
    ).fetchone()
    conn.close()
    return dict(row) if row else None


def create_course(name, datetime_val, teacher, max_students, fee_cents):
    conn = get_conn()
    cur = conn.execute(
        "INSERT INTO courses (name, datetime, teacher, max_students, fee_cents) VALUES (?, ?, ?, ?, ?)",
        (name, datetime_val, teacher, max_students, fee_cents),
    )
    conn.commit()
    cid = cur.lastrowid
    course = dict(conn.execute("SELECT * FROM courses WHERE id = ?", (cid,)).fetchone())
    course["enrolled_count"] = 0
    conn.close()
    return course


def update_course(cid, **kwargs):
    conn = get_conn()
    fields = []
    params = []
    for k in ("name", "datetime", "teacher", "max_students", "fee_cents"):
        if k in kwargs and kwargs[k] is not None:
            fields.append(f"{k} = ?")
            params.append(kwargs[k])
    if not fields:
        conn.close()
        return get_course(cid)
    params.append(cid)
    conn.execute(f"UPDATE courses SET {', '.join(fields)} WHERE id = ?", params)
    conn.commit()
    course = get_course(cid)
    conn.close()
    return course


def delete_course(cid):
    conn = get_conn()
    conn.execute("DELETE FROM courses WHERE id = ?", (cid,))
    conn.commit()
    conn.close()


def create_enrollment(student_id, course_id):
    conn = get_conn()
    course = conn.execute("SELECT * FROM courses WHERE id = ?", (course_id,)).fetchone()
    if not course:
        conn.close()
        return None, "课程不存在"
    count = conn.execute(
        "SELECT COUNT(*) FROM enrollments WHERE course_id = ?", (course_id,)
    ).fetchone()[0]
    if count >= course["max_students"]:
        conn.close()
        return None, "课程已满员，无法报名"
    existing = conn.execute(
        "SELECT id FROM enrollments WHERE student_id = ? AND course_id = ?",
        (student_id, course_id),
    ).fetchone()
    if existing:
        conn.close()
        return None, "该学员已报名此课程"
    cur = conn.execute(
        "INSERT INTO enrollments (student_id, course_id) VALUES (?, ?)",
        (student_id, course_id),
    )
    conn.commit()
    eid = cur.lastrowid
    enrollment = dict(
        conn.execute("SELECT * FROM enrollments WHERE id = ?", (eid,)).fetchone()
    )
    conn.close()
    return enrollment, None


def list_enrollments(course_id=None, student_id=None):
    conn = get_conn()
    sql = """SELECT e.*, s.name as student_name, c.name as course_name
             FROM enrollments e
             JOIN students s ON e.student_id = s.id
             JOIN courses c ON e.course_id = c.id WHERE 1=1"""
    params = []
    if course_id:
        sql += " AND e.course_id = ?"
        params.append(course_id)
    if student_id:
        sql += " AND e.student_id = ?"
        params.append(student_id)
    sql += " ORDER BY e.enrolled_at DESC"
    rows = conn.execute(sql, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def delete_enrollment(eid):
    conn = get_conn()
    conn.execute("DELETE FROM enrollments WHERE id = ?", (eid,))
    conn.commit()
    conn.close()


def create_checkin(student_id, course_id):
    conn = get_conn()
    enrollment = conn.execute(
        "SELECT id FROM enrollments WHERE student_id = ? AND course_id = ?",
        (student_id, course_id),
    ).fetchone()
    if not enrollment:
        conn.close()
        return None, "该学员未报名此课程，无法签到"
    cur = conn.execute(
        "INSERT INTO checkins (student_id, course_id) VALUES (?, ?)",
        (student_id, course_id),
    )
    conn.commit()
    cid = cur.lastrowid
    checkin = dict(
        conn.execute("SELECT * FROM checkins WHERE id = ?", (cid,)).fetchone()
    )
    conn.close()
    return checkin, None


def list_checkins(course_id=None):
    conn = get_conn()
    sql = """SELECT ck.*, s.name as student_name, c.name as course_name
             FROM checkins ck
             JOIN students s ON ck.student_id = s.id
             JOIN courses c ON ck.course_id = c.id WHERE 1=1"""
    params = []
    if course_id:
        sql += " AND ck.course_id = ?"
        params.append(course_id)
    sql += " ORDER BY ck.checked_in_at DESC"
    rows = conn.execute(sql, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def create_artwork(student_id, title, image_url, created_date):
    conn = get_conn()
    existing = conn.execute(
        "SELECT id FROM artworks WHERE student_id = ? AND created_date = ?",
        (student_id, created_date),
    ).fetchone()
    if existing:
        conn.close()
        return None, "每人每天只能提交一件作品"
    cur = conn.execute(
        "INSERT INTO artworks (student_id, title, image_url, created_date) VALUES (?, ?, ?, ?)",
        (student_id, title, image_url, created_date),
    )
    conn.commit()
    aid = cur.lastrowid
    artwork = dict(
        conn.execute("SELECT * FROM artworks WHERE id = ?", (aid,)).fetchone()
    )
    conn.close()
    return artwork, None


def list_artworks(student_id=None):
    conn = get_conn()
    sql = """SELECT a.*, s.name as student_name
             FROM artworks a
             JOIN students s ON a.student_id = s.id WHERE 1=1"""
    params = []
    if student_id:
        sql += " AND a.student_id = ?"
        params.append(student_id)
    sql += " ORDER BY a.submitted_at DESC"
    rows = conn.execute(sql, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_direction_stats():
    conn = get_conn()
    rows = conn.execute(
        """SELECT direction, COUNT(*) as count FROM students
           WHERE status = '在籍'
           AND created_at >= date('now','localtime','start of month')
           AND created_at < date('now','localtime','start of month','+1 month')
           GROUP BY direction ORDER BY count DESC"""
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]
