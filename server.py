import json
import os
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import db

HTML_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "index.html")
PORT = 4726


class PotteryHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def send_json(self, data, status=200):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def read_body(self):
        length = int(self.headers.get("Content-Length", 0))
        if length == 0:
            return {}
        raw = self.rfile.read(length)
        return json.loads(raw.decode("utf-8"))

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/")
        qs = parse_qs(parsed.query)

        if path == "" or path == "/":
            self.serve_index()
        elif path == "/api/students":
            self.handle_get_students(qs)
        elif path == "/api/courses":
            self.handle_get_courses()
        elif path == "/api/enrollments":
            self.handle_get_enrollments(qs)
        elif path == "/api/checkins":
            self.handle_get_checkins(qs)
        elif path == "/api/artworks":
            self.handle_get_artworks(qs)
        elif path == "/api/stats/directions":
            self.handle_get_direction_stats()
        else:
            self.send_json({"ok": False, "error": "未找到"}, 404)

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/")

        if path == "/api/students":
            self.handle_create_student()
        elif path == "/api/courses":
            self.handle_create_course()
        elif path == "/api/enrollments":
            self.handle_create_enrollment()
        elif path == "/api/checkins":
            self.handle_create_checkin()
        elif path == "/api/artworks":
            self.handle_create_artwork()
        else:
            self.send_json({"ok": False, "error": "未找到"}, 404)

    def do_PUT(self):
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/")
        parts = path.split("/")

        if len(parts) == 4 and parts[1] == "api":
            resource = parts[2]
            rid = parts[3]
            try:
                rid = int(rid)
            except ValueError:
                self.send_json({"ok": False, "error": "ID无效"}, 400)
                return
            if resource == "students":
                self.handle_update_student(rid)
            elif resource == "courses":
                self.handle_update_course(rid)
            else:
                self.send_json({"ok": False, "error": "未找到"}, 404)
        else:
            self.send_json({"ok": False, "error": "未找到"}, 404)

    def do_DELETE(self):
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/")
        parts = path.split("/")

        if len(parts) == 4 and parts[1] == "api":
            resource = parts[2]
            rid = parts[3]
            try:
                rid = int(rid)
            except ValueError:
                self.send_json({"ok": False, "error": "ID无效"}, 400)
                return
            if resource == "students":
                self.handle_delete_student(rid)
            elif resource == "courses":
                self.handle_delete_course(rid)
            elif resource == "enrollments":
                self.handle_delete_enrollment(rid)
            else:
                self.send_json({"ok": False, "error": "未找到"}, 404)
        else:
            self.send_json({"ok": False, "error": "未找到"}, 404)

    def serve_index(self):
        try:
            with open(HTML_PATH, "r", encoding="utf-8") as f:
                content = f.read().encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)
        except FileNotFoundError:
            self.send_json({"ok": False, "error": "index.html未找到"}, 500)

    def handle_get_students(self, qs):
        direction = qs.get("direction", [None])[0]
        status = qs.get("status", [None])[0]
        students = db.list_students(direction=direction, status=status)
        self.send_json({"ok": True, "students": students})

    def handle_create_student(self):
        body = self.read_body()
        try:
            student = db.create_student(
                name=body["name"],
                phone=body["phone"],
                direction=body["direction"],
                status=body.get("status", "在籍"),
            )
            self.send_json({"ok": True, "student": student}, 201)
        except Exception as e:
            self.send_json({"ok": False, "error": str(e)}, 400)

    def handle_update_student(self, sid):
        body = self.read_body()
        try:
            student = db.update_student(sid, **body)
            if student is None:
                self.send_json({"ok": False, "error": "学员不存在"}, 404)
            else:
                self.send_json({"ok": True, "student": student})
        except Exception as e:
            self.send_json({"ok": False, "error": str(e)}, 400)

    def handle_delete_student(self, sid):
        db.delete_student(sid)
        self.send_json({"ok": True})

    def handle_get_courses(self):
        courses = db.list_courses()
        self.send_json({"ok": True, "courses": courses})

    def handle_create_course(self):
        body = self.read_body()
        try:
            course = db.create_course(
                name=body["name"],
                datetime_val=body["datetime"],
                teacher=body["teacher"],
                max_students=body["max_students"],
                fee_cents=body["fee_cents"],
            )
            self.send_json({"ok": True, "course": course}, 201)
        except Exception as e:
            self.send_json({"ok": False, "error": str(e)}, 400)

    def handle_update_course(self, cid):
        body = self.read_body()
        try:
            course = db.update_course(cid, **body)
            if course is None:
                self.send_json({"ok": False, "error": "课程不存在"}, 404)
            else:
                self.send_json({"ok": True, "course": course})
        except Exception as e:
            self.send_json({"ok": False, "error": str(e)}, 400)

    def handle_delete_course(self, cid):
        db.delete_course(cid)
        self.send_json({"ok": True})

    def handle_get_enrollments(self, qs):
        course_id = qs.get("course_id", [None])[0]
        student_id = qs.get("student_id", [None])[0]
        enrollments = db.list_enrollments(
            course_id=int(course_id) if course_id else None,
            student_id=int(student_id) if student_id else None,
        )
        self.send_json({"ok": True, "enrollments": enrollments})

    def handle_create_enrollment(self):
        body = self.read_body()
        enrollment, error = db.create_enrollment(
            student_id=body["student_id"],
            course_id=body["course_id"],
        )
        if error:
            self.send_json({"ok": False, "error": error}, 400)
        else:
            self.send_json({"ok": True, "enrollment": enrollment}, 201)

    def handle_delete_enrollment(self, eid):
        db.delete_enrollment(eid)
        self.send_json({"ok": True})

    def handle_create_checkin(self):
        body = self.read_body()
        checkin, error = db.create_checkin(
            student_id=body["student_id"],
            course_id=body["course_id"],
        )
        if error:
            self.send_json({"ok": False, "error": error}, 400)
        else:
            self.send_json({"ok": True, "checkin": checkin}, 201)

    def handle_get_checkins(self, qs):
        course_id = qs.get("course_id", [None])[0]
        checkins = db.list_checkins(
            course_id=int(course_id) if course_id else None,
        )
        self.send_json({"ok": True, "checkins": checkins})

    def handle_get_artworks(self, qs):
        student_id = qs.get("student_id", [None])[0]
        artworks = db.list_artworks(
            student_id=int(student_id) if student_id else None,
        )
        self.send_json({"ok": True, "artworks": artworks})

    def handle_create_artwork(self):
        body = self.read_body()
        artwork, error = db.create_artwork(
            student_id=body["student_id"],
            title=body["title"],
            image_url=body["image_url"],
            created_date=body["created_date"],
        )
        if error:
            self.send_json({"ok": False, "error": error}, 400)
        else:
            self.send_json({"ok": True, "artwork": artwork}, 201)

    def handle_get_direction_stats(self):
        stats = db.get_direction_stats()
        self.send_json({"ok": True, "data": stats})


def main():
    db.init_db()
    server = HTTPServer(("127.0.0.1", PORT), PotteryHandler)
    print(f"陶艺工作室管理系统已启动 → http://localhost:{PORT}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n服务已停止")
        server.server_close()


if __name__ == "__main__":
    main()
