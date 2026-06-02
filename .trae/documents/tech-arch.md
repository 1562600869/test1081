## 1. 架构设计

```mermaid
graph TB
    subgraph "前端层"
        A["index.html<br/>原生JS单页应用"]
    end
    subgraph "后端层"
        B["server.py<br/>Python HTTPServer + API路由"]
    end
    subgraph "数据层"
        C["db.py<br/>SQLite操作封装"]
        D["pottery.db<br/>SQLite数据库文件"]
    end
    A -->|"fetch API"| B
    B -->|"调用数据库函数"| C
    C -->|"SQL操作"| D
```

## 2. 技术说明
- 前端：原生HTML5 + CSS3 + JavaScript（无框架）
- 后端：Python标准库 http.server（无第三方依赖）
- 数据库：Python标准库 sqlite3
- 初始化：`python server.py` 启动
- 端口：localhost:4726

## 3. 路由定义
| 路由 | 用途 |
|------|------|
| GET / | 返回index.html主页 |
| GET /api/students | 获取学员列表 |
| POST /api/students | 新增学员 |
| PUT /api/students/{id} | 编辑学员 |
| DELETE /api/students/{id} | 删除学员 |
| GET /api/courses | 获取课程列表 |
| POST /api/courses | 新增课程 |
| PUT /api/courses/{id} | 编辑课程 |
| DELETE /api/courses/{id} | 删除课程 |
| POST /api/enrollments | 学员报名课程 |
| DELETE /api/enrollments/{id} | 取消报名 |
| POST /api/checkins | 学员签到 |
| GET /api/artworks | 获取作品列表 |
| POST /api/artworks | 提交作品 |
| GET /api/stats/directions | 获取本月学习方向分布统计 |

## 4. API定义

### 4.1 学员相关
```typescript
interface Student {
  id: number
  name: string
  phone: string
  direction: "拉坯" | "手捏" | "泥板" | "综合"
  status: "在籍" | "暂停" | "退出"
  created_at: string
}

// POST /api/students
// Body: { name, phone, direction, status }
// Response: { ok: true, student: Student }

// PUT /api/students/{id}
// Body: { name?, phone?, direction?, status? }
// Response: { ok: true, student: Student }

// GET /api/students?direction=&status=
// Response: { ok: true, students: Student[] }
```

### 4.2 课程相关
```typescript
interface Course {
  id: number
  name: string
  datetime: string
  teacher: string
  max_students: number
  fee_cents: number
  enrolled_count: number
  created_at: string
}

// POST /api/courses
// Body: { name, datetime, teacher, max_students, fee_cents }
// Response: { ok: true, course: Course }

// GET /api/courses
// Response: { ok: true, courses: Course[] }
```

### 4.3 报名相关
```typescript
interface Enrollment {
  id: number
  student_id: number
  course_id: number
  enrolled_at: string
  student_name?: string
  course_name?: string
}

// POST /api/enrollments
// Body: { student_id, course_id }
// Response: { ok: true, enrollment: Enrollment } | { ok: false, error: string }
```

### 4.4 签到相关
```typescript
interface Checkin {
  id: number
  student_id: number
  course_id: number
  checked_in_at: string
}

// POST /api/checkins
// Body: { student_id, course_id }
// Response: { ok: true } | { ok: false, error: string }
```

### 4.5 作品相关
```typescript
interface Artwork {
  id: number
  student_id: number
  title: string
  image_url: string
  created_date: string
  submitted_at: string
  student_name?: string
}

// POST /api/artworks
// Body: { student_id, title, image_url, created_date }
// Response: { ok: true } | { ok: false, error: string }
```

### 4.6 统计相关
```typescript
// GET /api/stats/directions
// Response: { ok: true, data: [{ direction: string, count: number }] }
```

## 5. 服务器架构

```mermaid
graph LR
    A["HTTP请求"] --> B["PotteryHandler<br/>BaseHTTPRequestHandler"]
    B -->|"GET /"| C["serve_index()<br/>返回HTML"]
    B -->|"API请求"| D["route_api()<br/>路由分发"]
    D --> E["handle_students()"]
    D --> F["handle_courses()"]
    D --> G["handle_enrollments()"]
    D --> H["handle_checkins()"]
    D --> I["handle_artworks()"]
    D --> J["handle_stats()"]
```

## 6. 数据模型

### 6.1 ER图

```mermaid
erDiagram
    students {
        int id PK
        text name
        text phone
        text direction
        text status
        text created_at
    }
    courses {
        int id PK
        text name
        text datetime
        text teacher
        int max_students
        int fee_cents
        text created_at
    }
    enrollments {
        int id PK
        int student_id FK
        int course_id FK
        text enrolled_at
    }
    checkins {
        int id PK
        int student_id FK
        int course_id FK
        text checked_in_at
    }
    artworks {
        int id PK
        int student_id FK
        text title
        text image_url
        text created_date
        text submitted_at
    }
    students ||--o{ enrollments : "报名"
    courses ||--o{ enrollments : "被报名"
    students ||--o{ checkins : "签到"
    courses ||--o{ checkins : "被签到"
    students ||--o{ artworks : "提交"
```

### 6.2 DDL语句

```sql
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
    UNIQUE(student_id, course_id)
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
```
