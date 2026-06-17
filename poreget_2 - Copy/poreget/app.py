from flask import Flask, render_template, request, redirect, session
from werkzeug.security import generate_password_hash, check_password_hash
from flask import jsonify
import sqlite3
from flask import request, redirect, url_for
from werkzeug.utils import secure_filename
import os
app = Flask(__name__)
app.secret_key = "uniportal-secret-key"

def get_db_connection():

    DB_PATH = os.path.join(
        os.path.abspath(os.path.dirname(__file__)),
        "database.db"
    )

    conn = sqlite3.connect(DB_PATH, timeout=10)

    conn.row_factory = sqlite3.Row

    conn.execute("PRAGMA foreign_keys = ON")

    return conn
def init_db():
    conn = get_db_connection()
    c = conn.cursor()
# 1. جدول الأقسام
    c.executescript("""
CREATE TABLE IF NOT EXISTS DEPARTMENT (
    Department_ID      INTEGER PRIMARY KEY AUTOINCREMENT,
    Department_Name    TEXT NOT NULL
);
""")
    c.execute("SELECT COUNT(*) FROM DEPARTMENT")
    if c.fetchone()[0] == 0:
     c.execute("INSERT INTO DEPARTMENT (Department_Name) VALUES ('Computer Science')")
     c.execute("INSERT INTO DEPARTMENT (Department_Name) VALUES ('Information Systems')")
    

# 2. جدول الطلاب
    c.execute("""
CREATE TABLE IF NOT EXISTS STUDENT (
    Student_ID         INTEGER PRIMARY KEY  AUTOINCREMENT,
    Full_Name          TEXT NOT NULL,
    National_ID        TEXT NOT NULL,
    Email              TEXT UNIQUE NOT NULL,
    Password              TEXT NOT NULL,
    Avatar             TEXT,
    Stud_Level         INTEGER NOT NULL,
    Dept_ID            INTEGER NOT NULL,
    FOREIGN KEY (Dept_ID) REFERENCES DEPARTMENT(Department_ID)
);
""")

# 3. جدول الموظفين/الدكاترة
    c.execute("""
CREATE TABLE IF NOT EXISTS STAFF (
    Staff_ID           INTEGER PRIMARY KEY AUTOINCREMENT,
    Staff_Name         TEXT NOT NULL,
    Email              TEXT UNIQUE NOT NULL,
    Phone              TEXT NOT NULL,
    Password              TEXT NOT NULL,
    staff_type         TEXT NOT NULL
);
""")
    c.execute("SELECT COUNT(*) FROM STAFF")
    if c.fetchone()[0] == 0:
        c.execute("""
        INSERT INTO STAFF (Staff_Name, Email, Phone, Password, staff_type)
        VALUES (?, ?, ?, ?, ?)
        """, (
            "Admin",
            "admin@test.com",
            "01000000000",
            generate_password_hash("1234"),
            "admin"
        ))
    

# 4. جدول المواد
    c.execute("""
CREATE TABLE IF NOT EXISTS COURSES (
    Course_ID          INTEGER PRIMARY KEY AUTOINCREMENT,
    Course_Code        TEXT UNIQUE NOT NULL,
    Course_Name        TEXT NOT NULL,
    Dept_ID            INTEGER NOT NULL,
    Course_Level       INTEGER,
    Max_Grade          INTEGER DEFAULT 100, 
    Semester           INTEGER CHECK (Semester IN (1, 2)), 
    Status             TEXT DEFAULT 'Active',
    FOREIGN KEY (Dept_ID) REFERENCES DEPARTMENT(Department_ID)
);
""")
# 5. مواد الطلاب (الربط بين الطالب والمادة)
    c.execute("""
CREATE TABLE IF NOT EXISTS STUDENT_COURSES (
    ID INTEGER PRIMARY KEY AUTOINCREMENT,
    Student_ID INTEGER NOT NULL,
    Course_ID INTEGER NOT NULL,
    FOREIGN KEY (Student_ID) REFERENCES STUDENT(Student_ID) ON DELETE CASCADE,
    FOREIGN KEY (Course_ID) REFERENCES COURSES(Course_ID) ON DELETE CASCADE
);
""")

# 6. جدول الامتحانات
    c.execute("""
CREATE TABLE IF NOT EXISTS EXAMS (
    Exam_ID            INTEGER PRIMARY KEY AUTOINCREMENT,
    Exam_Name          TEXT NOT NULL,
    Course_ID          INTEGER NOT NULL, 
    Exam_Date          TEXT NOT NULL,
    Exam_Time          TEXT NOT NULL,
    Exam_Room          TEXT,
    Term               TEXT NOT NULL,
    Exam_Type        TEXT,
    FOREIGN KEY (Course_ID) REFERENCES COURSES(Course_ID)
);
""")

# 7. جدول المصاريف
    c.execute("""
CREATE TABLE IF NOT EXISTS FEES (
    Fee_id INTEGER PRIMARY KEY AUTOINCREMENT,
    Student_ID INTEGER NOT NULL,

    Total_amount REAL NOT NULL,   -- المطلوب
    Paid_amount REAL NOT NULL DEFAULT 0,  -- المدفوع

    Payment_Status TEXT DEFAULT 'Unpaid'
        CHECK (Payment_Status IN ('Paid', 'Partial', 'Unpaid')),

    Last_Payment_Date TEXT DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (Student_ID) REFERENCES STUDENT(Student_ID)
        ON DELETE CASCADE
);
""")
# 8. جدول المصاريف
    c.execute("""
CREATE TABLE IF NOT EXISTS PAYMENTS (
    Payment_ID INTEGER PRIMARY KEY AUTOINCREMENT,
    Student_ID INTEGER NOT NULL,
    Receipt TEXT,
    Payment_Date TEXT DEFAULT CURRENT_TIMESTAMP,
    Description TEXT,
    Amount REAL NOT NULL,
    Status TEXT DEFAULT 'Confirmed',
    FOREIGN KEY(Student_ID) REFERENCES STUDENT(Student_ID)
);
""")

# 8. جدول درجات الطلاب في الامتحانات
    c.execute("""
CREATE TABLE IF NOT EXISTS STUDENT_EXAMS (
    ID                  INTEGER PRIMARY KEY AUTOINCREMENT,
    Student_ID          INTEGER NOT NULL,
    Exam_ID             INTEGER NOT NULL,
    Score               REAL,
    Attendance_Status   TEXT NOT NULL CHECK (Attendance_Status IN ('Present', 'Absent')),
    Exam_Room           TEXT NULL,
    UNIQUE (Student_ID, Exam_ID),
    FOREIGN KEY (Student_ID) REFERENCES STUDENT(Student_ID) ON DELETE CASCADE ON UPDATE CASCADE,
    FOREIGN KEY (Exam_ID) REFERENCES EXAMS(Exam_ID) ON DELETE CASCADE ON UPDATE CASCADE
              
);
""")

# 9. جدول الأعذار الطبية
    c.execute("""
CREATE TABLE IF NOT EXISTS MEDICAL_EXCUSES (
    Excuse_ID          INTEGER PRIMARY KEY AUTOINCREMENT,
    Student_ID         INTEGER NOT NULL,
    Staff_ID           INTEGER NULL,
    Excuse_Details     TEXT NOT NULL,
    Attachment_Path    TEXT NOT NULL,
    Status             TEXT DEFAULT 'Pending' CHECK (Status IN ('Pending', 'Approved', 'Rejected')) NOT NULL,
    FOREIGN KEY (Student_ID) REFERENCES STUDENT(Student_ID) ON DELETE CASCADE ON UPDATE CASCADE,
    FOREIGN KEY (Staff_ID) REFERENCES STAFF(Staff_ID) ON DELETE SET NULL ON UPDATE CASCADE
);
""")

# 10. جدول الشكاوى
    c.execute("""
CREATE TABLE IF NOT EXISTS COMPLAINTS (
    complaint_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    Student_ID         INTEGER NOT NULL,
    complaint_subject  TEXT NOT NULL,
    Complaint_Text     TEXT NOT NULL,
    submission_date    TEXT DEFAULT CURRENT_TIMESTAMP NOT NULL,
    Reply_Text         TEXT NULL,
    Status             TEXT DEFAULT 'Open' NOT NULL CHECK (Status IN ('Open', 'In Progress', 'Closed')),
    FOREIGN KEY (Student_ID) REFERENCES STUDENT(Student_ID) ON DELETE CASCADE ON UPDATE CASCADE
);
""")

# 11. جدول القبول
    c.execute("""
CREATE TABLE IF NOT EXISTS ADMISSIONS (
    Admission_ID        INTEGER PRIMARY KEY AUTOINCREMENT,
    student_name        TEXT NOT NULL,
    national_id         TEXT NOT NULL,
    phone              TEXT,
    total_marks        REAL,
    percentage         REAL,
    dept               TEXT,
    file               TEXT,
    Admission_Status   TEXT NOT NULL DEFAULT 'Pending'
        CHECK (Admission_Status IN ('Pending', 'Accepted', 'Rejected')),
    Application_Date   TEXT DEFAULT CURRENT_TIMESTAMP
);""")
    

    conn.commit()
    conn.close()
    
    
#================================
@app.route("/check_admission", methods=["GET", "POST"])
def check_admission():

    data = None

    if request.method == "POST":

        national_id = request.form["national_id"]

        conn = get_db_connection()
        cur = conn.cursor()

        cur.execute("""
            SELECT
                student_name,
                dept,
                Admission_Status,
                Application_Date
            FROM ADMISSIONS
            WHERE national_id = ?
            ORDER BY Admission_ID DESC
        """, (national_id,))

        data = cur.fetchone()

        conn.close()

    return render_template(
        "check_admission.html",
        data=data
    )
#=====================================
@app.route('/delete_admission/<int:id>', methods=['POST'])
def delete_admission(id):

    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute("""
        DELETE FROM ADMISSIONS
        WHERE Admission_ID = ?
    """, (id,))

    conn.commit()
    conn.close()

    return redirect('/Admission')
#=============== Home==================
@app.route("/")
def home():

    if "user_id" not in session:
        return redirect("/login")

    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute("""
        SELECT STUDENT.*, DEPARTMENT.Department_Name
        FROM STUDENT
        JOIN DEPARTMENT ON STUDENT.Dept_ID = DEPARTMENT.Department_ID
        WHERE Student_ID = ?
    """, (session["user_id"],))

    student = cur.fetchone()

    cur.execute("""
        SELECT COURSES.Course_Name, COURSES.Course_Code
        FROM STUDENT_COURSES
        JOIN COURSES ON STUDENT_COURSES.Course_ID = COURSES.Course_ID
        WHERE STUDENT_COURSES.Student_ID = ?
    """, (session["user_id"],))

    courses = cur.fetchall()

    cur.execute("""
        SELECT 
            IFNULL(Paid_amount, 0) AS Paid_amount,
            (IFNULL(Total_amount, 0) - IFNULL(Paid_amount, 0)) AS Remaining
        FROM FEES
        WHERE Student_ID = ?
    """, (session["user_id"],))

    fees = cur.fetchone()

    if not fees:
        fees = {
            "Paid_amount": 0,
            "Remaining": 0
        }

    notifications_count = 0

    # هنا كان عندك خطأ
    if fees and fees["Remaining"] > 0:
        notifications_count += 1

    if len(courses) > 5:
        notifications_count += 1

    notifications_count += 1

    conn.close()

    return render_template(
        "home.html",
        student=student,
        courses=courses,
        notifications_count=notifications_count,
        fees=fees
    )
# ================= register =================
@app.route('/submit_enrollment', methods=['POST'])
def submit_enrollment():

    conn = None

    try:
        name = request.form['student_name']
        national_id = request.form['national_id']
        phone = request.form['phone']
        marks = request.form['total_marks']
        percent = request.form['percentage']
        dept = request.form['desired_dept']

        file = request.files.get('nomination_card')

        if not file:
            return "No file uploaded", 400

        os.makedirs("static/uploads", exist_ok=True)

        filename = file.filename
        upload_path = os.path.join("static/uploads", filename)

        file.save(upload_path)

        conn = get_db_connection()
        cur = conn.cursor()

        cur.execute("""
            INSERT INTO ADMISSIONS
            (student_name, national_id, phone, total_marks, percentage, dept, file)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            name,
            national_id,
            phone,
            marks,
            percent,
            dept,
            filename
        ))

        conn.commit()

        return render_template("welcome.html")

    except Exception as e:

        if conn:
            conn.rollback()

        print("ERROR:", e)

        return str(e), 500

    finally:

        if conn:
            conn.close()

@app.route('/Admission')
def Admission():

    conn = get_db_connection()
    conn.row_factory = sqlite3.Row

    cur = conn.cursor()

    cur.execute("""
        SELECT *
        FROM ADMISSIONS
        ORDER BY Admission_ID DESC
    """)

    data = cur.fetchall()

    conn.close()

    return render_template(
        "Admission.html",
        data=data
    )
#=========================================
@app.route('/admin/enrollments')
def admin_enrollments():
    try:
        c = get_db_connection()
        cur = c.cursor()

        cur.execute("""
            SELECT *
            FROM ADMISSIONS
            ORDER BY Admission_ID DESC
        """)

        data = cur.fetchall()
        c.close()

        return render_template("admin_enrollments.html", data=data)

    except Exception as e:
        print("ADMIN ERROR:", e)
        return "error", 500
@app.route("/register")
def register():
    return render_template("register.html")
@app.route('/accept_admission/<int:id>', methods=['POST'])
def accept_admission(id):

    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute("""
        UPDATE ADMISSIONS
        SET Admission_Status = 'Accepted'
        WHERE Admission_ID = ?
    """, (id,))

    conn.commit()
    conn.close()

    return redirect('/Admission')


@app.route('/reject_admission/<int:id>', methods=['POST'])
def reject_admission(id):

    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute("""
        UPDATE ADMISSIONS
        SET Admission_Status = 'Rejected'
        WHERE Admission_ID = ?
    """, (id,))

    conn.commit()
    conn.close()

    return redirect('/Admission')
# ================= login =================
@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form["email"]
        password = request.form["password"]

        conn = get_db_connection()
        c = conn.cursor()

        # ===== check student =====
        c.execute("SELECT * FROM STUDENT WHERE Email=?", (email,))
        student = c.fetchone()

        # ===== check staff =====
        c.execute("SELECT * FROM STAFF WHERE Email=?", (email,))
        staff = c.fetchone()

        # =========================
        # 👨‍🎓 STUDENT LOGIN
        # =========================
        if student and student[4] and check_password_hash(student[4], password):

            session["user_id"] = student[0]
            session["role"] = "student"

            conn.close()

            return redirect("/")

        # =========================
        # 🧑‍💼 ADMIN LOGIN
        # =========================
        if staff and check_password_hash(staff[4], password):

            session["role"] = "admin"
            session["admin_id"] = staff[0]

            conn.close()

            return redirect("/dashboard")

        conn.close()

        return "Invalid Email or Password"

    return render_template("login.html")
#=====================================================

#=========================== courses ================================
@app.route('/course')
def courses():
    c = get_db_connection()
    c.row_factory = sqlite3.Row
    cur = c.cursor()

    cur.execute("""
    SELECT
        COURSES.Course_ID,
        COURSES.Course_Name,
        COURSES.Course_Code,
        COURSES.Course_Level,
        DEPARTMENT.Department_Name

    FROM COURSES

    LEFT JOIN DEPARTMENT
    ON COURSES.Dept_ID = DEPARTMENT.Department_ID
""")

    data = cur.fetchall()
    c.close()

    return render_template("course.html", courses=data)

# ================== ADD COURSE ==================
@app.route('/add_course', methods=['POST'])
def add_course():

    name = request.form['Course_Name']
    code = request.form['Course_Code']
    dept = request.form['dept']
    level = request.form['level']

    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute("""
            INSERT INTO courses (Course_Name, Course_Code, Dept_ID, Course_Level)
            VALUES (?, ?, ?, ?)
        """, (name, code, dept, level))

    conn.commit()

    return redirect('/course')

# ================== UPDATE COURSE ==================
@app.route('/update_course', methods=['POST'])
def update_course():
    c = None
    try:
        name = request.form['Course_Name']
        code = request.form['Course_Code']
        dept = request.form['dept']
        level = request.form['level']

        c = get_db_connection()
        cur = c.cursor()

        cur.execute("""
            UPDATE COURSES
            SET Course_Name = ?, Dept_ID = ?, Course_Level = ?
            WHERE Course_Code = ?
        """, (name, dept, level, code))

        c.commit()
        return redirect('/course')

    except Exception as e:
        print("UPDATE ERROR:", e)
        return "error", 500

    finally:
        if c:
            c.close()
# ================== DELETE COURSE ==================
@app.route('/delete_course/<string:code>', methods=['POST'])
def delete_course(code):
    try:
        c = get_db_connection()
        cur = c.cursor()

        cur.execute("DELETE FROM COURSES WHERE Course_Code = ?", (code,))

        c.commit()
        c.close()

        return "OK", 200

    except Exception as e:
        print("DELETE ERROR:", e)
        return "FAIL", 500
#================================
@app.route('/my_courses')
def my_courses():

    if "user_id" not in session:
        return redirect("/login")

    conn = get_db_connection()
    cur = conn.cursor()

    # نجيب بيانات الطالب
    cur.execute("""
        SELECT Dept_ID 
        FROM STUDENT 
        WHERE Student_ID = ?
    """, (session["user_id"],))

    student = cur.fetchone()
    dept_id = student[0]

    # نجيب كورسات نفس القسم
    cur.execute("""
        SELECT Course_Name, Course_Code
        FROM COURSES
        WHERE Dept_ID = ?
    """, (dept_id,))

    courses = cur.fetchall()

    conn.close()

    return render_template("my_courses.html", courses=courses)
#================================
@app.route("/add_student", methods=["POST"])
def add_student():

    full_name = request.form["full_name"]
    national_id = request.form["national_id"]
    email = request.form["email"]
    password = generate_password_hash(request.form["Password"])
    dept_id = request.form["dept_id"]
    level = request.form["level"]

    conn = get_db_connection()
    cur = conn.cursor()

    # 1. إضافة الطالب
    cur.execute("""
        INSERT INTO STUDENT
        (Full_Name, National_ID, Email, Password, Stud_Level, Dept_ID)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        full_name,
        national_id,
        email,
        password,
        level,
        dept_id
    ))

    # 2. نجيب ID الطالب الجديد
    student_id = cur.lastrowid

    # 3. إضافة المصاريف مباشرة
    cur.execute("""
        INSERT INTO FEES (Student_ID, Total_amount, Paid_amount, Payment_Status)
        VALUES (?, 15000, 0, 'Unpaid')
    """, (student_id,))

    conn.commit()
    conn.close()

    return redirect("/managment")
#========================
@app.route("/student/<int:student_id>")
def view_student(student_id):
    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute("""
        SELECT STUDENT.*, DEPARTMENT.Department_Name
        FROM STUDENT
        JOIN DEPARTMENT ON STUDENT.Dept_ID = DEPARTMENT.Department_ID
        WHERE Student_ID = ?
    """, (student_id,))

    student = cur.fetchone()
    conn.close()

    return render_template("student_profile.html", user=student)
@app.route("/edit_student/<int:student_id>", methods=["GET", "POST"])
def edit_student(student_id):
    conn = get_db_connection()
    cur = conn.cursor()

    if request.method == "POST":
        full_name = request.form["full_name"]
        email = request.form["email"]
        level = request.form["level"]
        dept_id = request.form["dept_id"]

        cur.execute("""
            UPDATE STUDENT
            SET Full_Name=?, Email=?, Stud_Level=?, Dept_ID=?
            WHERE Student_ID=?
        """, (full_name, email, level, dept_id, student_id))

        conn.commit()
        conn.close()
        return redirect("/managment")

    cur.execute("SELECT * FROM STUDENT WHERE Student_ID=?", (student_id,))
    student = cur.fetchone()
    conn.close()

    return render_template("edit_student.html", student=student)
@app.route("/delete_student/<int:student_id>", methods=["POST"])
def delete_student(student_id):
    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute("DELETE FROM STUDENT WHERE Student_ID=?", (student_id,))
    conn.commit()
    conn.close()

    return redirect("/managment")
#========================
@app.route("/managment")
def managment():
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("""
   SELECT 
    STUDENT.Student_ID,
    STUDENT.Full_Name,
    STUDENT.Stud_Level,
    DEPARTMENT.Department_Name
      FROM STUDENT
    JOIN DEPARTMENT
    ON STUDENT.Dept_ID = DEPARTMENT.Department_ID
     """)

    students = cur.fetchall()
    conn.close()

    return render_template("managment.html", students=students)


#===================== fees =====================

#=====================================
@app.route("/student_fees")
def student_fees():

    if "user_id" not in session:
        return redirect("/login")

    c = get_db_connection()
    c.row_factory = sqlite3.Row
    cur = c.cursor()

    # ملخص الرسوم
    cur.execute("""
        SELECT 
            Total_amount,
            Paid_amount,
            (Total_amount - Paid_amount) AS Remaining
        FROM FEES
        WHERE Student_ID = ?
    """, (session["user_id"],))

    fees = cur.fetchone()

    # سجل المدفوعات (لازم يكون عندك جدول Payments لو طبقنا الصح)
    cur.execute("""
        SELECT 
            Receipt AS receipt,
            Payment_Date AS date,
            Description AS description,
            Amount AS amount,
            Status AS status
        FROM PAYMENTS
        WHERE Student_ID = ?
        ORDER BY Payment_Date DESC
    """, (session["user_id"],))

    payments = cur.fetchall()

    c.close()

    return render_template("student_fees.html",
                           fees=fees,
                           payments=payments)
#=====================================
@app.route("/admissonn")
def admissonn():

    conn = get_db_connection()
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    # ======================
    # الإحصائيات
    # ======================

    # الأعذار الجديدة
    cur.execute("""
        SELECT COUNT(*)
        FROM MEDICAL_EXCUSES
        WHERE Status = 'Pending'
    """)
    medical_count = cur.fetchone()[0]

    # التظلمات المفتوحة
    cur.execute("""
        SELECT COUNT(*)
        FROM COMPLAINTS
        WHERE Status = 'Open'
    """)
    appeal_count = cur.fetchone()[0]

    # الطلبات المنتهية
    cur.execute("""
        SELECT COUNT(*)
        FROM COMPLAINTS
        WHERE Status = 'Closed'
    """)
    completed_count = cur.fetchone()[0]

    # ======================
    # جلب كل الطلبات
    # ======================

    cur.execute("""
        SELECT
            COMPLAINTS.complaint_id AS request_id,

            STUDENT.Full_Name,
            STUDENT.Student_ID,

            COMPLAINTS.complaint_subject,

            COMPLAINTS.Complaint_Text,

            COMPLAINTS.Status,

            COMPLAINTS.Reply_Text,

            'complaint' AS req_type,

            NULL AS attachment

        FROM COMPLAINTS

        JOIN STUDENT
        ON STUDENT.Student_ID = COMPLAINTS.Student_ID
    """)

    complaints = cur.fetchall()

    cur.execute("""
        SELECT
            MEDICAL_EXCUSES.Excuse_ID AS request_id,

            STUDENT.Full_Name,
            STUDENT.Student_ID,

            'عذر طبي' AS complaint_subject,

            MEDICAL_EXCUSES.Excuse_Details
            AS Complaint_Text,

            MEDICAL_EXCUSES.Status,

            NULL AS Reply_Text,

            'medical' AS req_type,

            MEDICAL_EXCUSES.Attachment_Path
            AS attachment

        FROM MEDICAL_EXCUSES

        JOIN STUDENT
        ON STUDENT.Student_ID =
           MEDICAL_EXCUSES.Student_ID
    """)

    medical = cur.fetchall()

    requests = list(complaints) + list(medical)

    conn.close()

    return render_template(
        "admissonn.html",

        requests=requests,

        medical_count=medical_count,
        appeal_count=appeal_count,
        completed_count=completed_count
    )
#=====================================

@app.route("/dashboard")
def dashboard():

    if "role" not in session:
     return redirect("/login")

    if session.get("role") != "admin":
        return "Unauthorized", 403
  
    conn = get_db_connection()
    conn.row_factory = sqlite3.Row
    c = conn.cursor()

    # =========================
    # الإحصائيات
    # =========================

    c.execute("SELECT COUNT(*) FROM STUDENT")
    total_students = c.fetchone()[0]

    c.execute("""
        SELECT COUNT(*)
        FROM ADMISSIONS
        WHERE Admission_Status = 'Pending'
    """)
    new_applications = c.fetchone()[0]

    c.execute("""
        SELECT COUNT(*)
        FROM COMPLAINTS
        WHERE Status = 'Open'
    """)
    open_complaints = c.fetchone()[0]

    c.execute("""
        SELECT SUM(Total_amount - Paid_amount)
        FROM FEES
        WHERE Payment_Status != 'Paid'
    """)

    result = c.fetchone()[0]

    late_fees = result if result else 0

    # =========================
    # الشكاوى والتظلمات
    # =========================

    c.execute("""
        SELECT
            COMPLAINTS.complaint_id AS id,
            STUDENT.Full_Name,
            COMPLAINTS.complaint_subject,
            COMPLAINTS.Complaint_Text,
            COMPLAINTS.Status,
            COMPLAINTS.submission_date,
            COMPLAINTS.Reply_Text
        FROM COMPLAINTS

        JOIN STUDENT
        ON STUDENT.Student_ID = COMPLAINTS.Student_ID

        ORDER BY COMPLAINTS.submission_date DESC
    """)

    complaints = c.fetchall()

    # =========================
    # الأعذار الطبية
    # =========================

    c.execute("""
        SELECT
            MEDICAL_EXCUSES.Excuse_ID AS id,
            STUDENT.Full_Name,
            MEDICAL_EXCUSES.Excuse_Details,
            MEDICAL_EXCUSES.Attachment_Path,
            MEDICAL_EXCUSES.Status
        FROM MEDICAL_EXCUSES

        JOIN STUDENT
        ON STUDENT.Student_ID = MEDICAL_EXCUSES.Student_ID

        ORDER BY MEDICAL_EXCUSES.Excuse_ID DESC
    """)

    medical_requests = c.fetchall()

    conn.close()

    return render_template(
        "dashboard.html",

        total_students=total_students,
        new_applications=new_applications,
        open_complaints=open_complaints,
        late_fees=late_fees,

        complaints=complaints,
        medical_requests=medical_requests
    )
#===================================
@app.route("/update_request", methods=["POST"])
def update_request():

    request_id = request.form["request_id"]
    status = request.form["final_status"]
    note = request.form.get("admin_note")

    conn = get_db_connection()
    cur = conn.cursor()

    # تحديث الشكاوى
    cur.execute("""
        UPDATE COMPLAINTS
        SET
            Status = ?,
            Reply_Text = ?
        WHERE complaint_id = ?
    """, (
        "Closed" if status == "approved"
        else "Rejected",

        note if note else "تم قبول الطلب",

        request_id.replace("#REQ-", "")
    ))

    # تحديث الأعذار الطبية
    cur.execute("""
        UPDATE MEDICAL_EXCUSES
        SET Status = ?
        WHERE Excuse_ID = ?
    """, (
        "Approved" if status == "approved"
        else "Rejected",

        request_id.replace("#REQ-", "")
    ))

    conn.commit()
    conn.close()

    return redirect("/dashboard")
#====================================
@app.route("/reply_complaint/<int:id>", methods=["POST"])
def reply_complaint(id):

    reply = request.form["reply"]
    status = request.form["status"]

    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute("""
        UPDATE COMPLAINTS
        SET Reply_Text = ?,
            Status = ?
        WHERE complaint_id = ?
    """, (reply, status, id))

    conn.commit()
    conn.close()

    return redirect("/dashboard")
#==============================
@app.route("/update_medical/<int:id>", methods=["POST"])
def update_medical(id):

    status = request.form["status"]

    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute("""
        UPDATE MEDICAL_EXCUSES
        SET Status = ?
        WHERE Excuse_ID = ?
    """, (status, id))

    conn.commit()
    conn.close()

    return redirect("/dashboard")
#===================================
@app.route("/fees")
def admin_fees():

    c = get_db_connection()
    c.row_factory = sqlite3.Row
    c = c.cursor()

    c.execute("""
    SELECT 
        STUDENT.Student_ID,
        STUDENT.Full_Name,
        IFNULL(FEES.Total_amount, 0) AS Total_amount,
        IFNULL(FEES.Paid_amount, 0) AS Paid_amount,
        (IFNULL(FEES.Total_amount, 0) - IFNULL(FEES.Paid_amount, 0)) AS Remaining,
        IFNULL(FEES.Payment_Status, 'Unpaid') AS Payment_Status
    FROM STUDENT
    LEFT JOIN FEES ON STUDENT.Student_ID = FEES.Student_ID
    """)

    data = c.fetchall()
    c.close()

    return render_template("fees.html", data=data)
#====================================
@app.route("/admin/pay", methods=["POST"])
def admin_pay():

    student_id = request.form["student_id"]
    amount = float(request.form["amount"])

    c = get_db_connection()
    cur = c.cursor()

    # تحديث المدفوع + الحالة في نفس الاستعلام (مهم)
    cur.execute("""
        UPDATE FEES
        SET 
            Paid_amount = Paid_amount + ?,
            Payment_Status =
                CASE
                    WHEN (Paid_amount + ?) >= Total_amount THEN 'Paid'
                    WHEN (Paid_amount + ?) > 0 THEN 'Partial'
                    ELSE 'Unpaid'
                END
        WHERE Student_ID = ?
    """, (amount, amount, amount, student_id))

    c.commit()
    c.close()

    return jsonify({"status": "success"})
#===============================
@app.route("/student_exams")
def student_exams():

    student_id = session.get("user_id")

    if not student_id:
        return redirect("/login")

    conn = get_db_connection()
    conn.row_factory = sqlite3.Row  # مهم جدًا
    cur = conn.cursor()

    cur.execute("""
    SELECT 
        COURSES.Course_Name,
        EXAMS.Exam_Name,
        EXAMS.Exam_Date,
        EXAMS.Exam_Time,
        EXAMS.Exam_Room,
        EXAMS.Exam_Type
    FROM EXAMS           
    JOIN COURSES ON EXAMS.Course_ID = COURSES.Course_ID
    ORDER BY EXAMS.Exam_Date ASC
""")
    
    exams = cur.fetchall()

    results = cur.fetchall()

    conn.close()

    return render_template(
        "student_exams.html",
        results=results,
        exams=exams
    )
#================================
@app.route("/Exams")
def exams():
    conn = get_db_connection()
    cur = conn.cursor()

    # 1. جلب الامتحانات (ستظهر فارغة حتى تنجح أول عملية إضافة)
    cur.execute("""
        SELECT 
            E.Exam_ID, E.Exam_Name, C.Course_Name, 
            E.Exam_Date, E.Exam_Time, E.Exam_Room, 
            E.Term, E.Exam_Type
        FROM EXAMS E
        LEFT JOIN COURSES C ON E.Course_ID = C.Course_ID
        ORDER BY E.Exam_Date DESC
    """)
    exams_list = cur.fetchall()

    # 2. جلب المواد (ضروري جداً لكي يختار الأدمن المادة عند الإضافة)
    cur.execute("SELECT Course_ID, Course_Name FROM COURSES")
    courses_list = cur.fetchall()

    conn.close()
    return render_template("Exams.html", exams=exams_list, courses=courses_list)
    
   
#===============================
@app.route("/add_exam", methods=["POST"])
def add_exam():
    conn = get_db_connection()
    cur = conn.cursor()

    # استلام البيانات
    course_id = request.form.get("course_id")
    exam_date = request.form.get("exam_date")
    exam_time = request.form.get("exam_time")
    exam_room = request.form.get("exam_room")
    exam_type = request.form.get("exam_type")
    term = request.form.get("term")

    # اسم الامتحان
    exam_name = f"امتحان {exam_type}"

    try:
        cur.execute("""
            INSERT INTO EXAMS 
            (Exam_Name, Course_ID, Exam_Date, Exam_Time, Exam_Room, Term, Exam_Type)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            exam_name,
            course_id,
            exam_date,
            exam_time,
            exam_room,
            term,
            exam_type
        ))

        conn.commit()
        print("تمت إضافة الامتحان بنجاح!")

    except Exception as e:
        conn.rollback()
        print("ERROR:", e)
        return f"Error: {e}"

    finally:
        conn.close()

    return redirect("/Exams")
@app.route('/delete_exam/<int:exam_id>')
def delete_exam(exam_id):
    conn = get_db_connection()
    cur = conn.cursor()
    
    # تنفيذ أمر الحذف بناءً على المعرف
    cur.execute("DELETE FROM EXAMS WHERE Exam_ID = ?", (exam_id,))
    
    conn.commit()
    conn.close()
    return redirect('/Exams')
#===============================
@app.route("/process_request", methods=["POST"])
def process_request():

    if "user_id" not in session:
        return redirect("/login")

    request_type = request.form["request_type"]
    subject_name = request.form.get("subject_name")
    details = request.form["details"]

    attachment_name = None

    # ===== رفع الملف =====
    file = request.files.get("attachment")

    if file and file.filename != "":

        upload_folder = os.path.join("static", "uploads")

        if not os.path.exists(upload_folder):
            os.makedirs(upload_folder)

        attachment_name = file.filename

        file.save(
            os.path.join(upload_folder, attachment_name)
        )

    conn = get_db_connection()
    cur = conn.cursor()

    try:

        # ===== شكوى =====
        if request_type == "complaint":

            cur.execute("""
                INSERT INTO COMPLAINTS
                (
                    Student_ID,
                    complaint_subject,
                    Complaint_Text
                )
                VALUES (?, ?, ?)
            """, (
                session["user_id"],
                subject_name if subject_name else "شكوى عامة",
                details
            ))

        # ===== عذر طبي =====
        elif request_type == "medical":

            cur.execute("""
                INSERT INTO MEDICAL_EXCUSES
                (
                    Student_ID,
                    Excuse_Details,
                    Attachment_Path
                )
                VALUES (?, ?, ?)
            """, (
                session["user_id"],
                details,
                attachment_name
            ))

        # ===== تظلم =====
        elif request_type == "appeal":

            cur.execute("""
                INSERT INTO COMPLAINTS
                (
                    Student_ID,
                    complaint_subject,
                    Complaint_Text
                )
                VALUES (?, ?, ?)
            """, (
                session["user_id"],
                "تظلم - " + subject_name,
                details
            ))

        conn.commit()

    except Exception as e:

        conn.rollback()
        return f"Database Error: {e}"

    finally:

        conn.close()

    return redirect("/student_complaints")
#==============================
@app.route("/student/delete_request", methods=["POST"])
def student_delete_request():

    if "user_id" not in session:
        return redirect("/login")

    request_id = request.form.get("request_id")
    request_type = request.form.get("request_type")

    conn = get_db_connection()
    cur = conn.cursor()

    try:

        if request_type == "complaint":

            cur.execute("""
                DELETE FROM COMPLAINTS
                WHERE complaint_id = ? AND Student_ID = ?
            """, (request_id, session["user_id"]))

        elif request_type == "medical":

            cur.execute("""
                SELECT Attachment_Path
                FROM MEDICAL_EXCUSES
                WHERE Excuse_ID = ? AND Student_ID = ?
            """, (request_id, session["user_id"]))

            file_data = cur.fetchone()

            if file_data and file_data[0]:

                file_path = os.path.join("static", "uploads", file_data[0])

                if os.path.exists(file_path):
                    os.remove(file_path)

            cur.execute("""
                DELETE FROM MEDICAL_EXCUSES
                WHERE Excuse_ID = ? AND Student_ID = ?
            """, (request_id, session["user_id"]))

        # 🔥 مهم جدًا: مفيش حاجة تتكتب للأدمن هنا
        # لأن الأدمن بيقرأ من نفس الجداول

        conn.commit()

    except Exception as e:
        conn.rollback()
        return f"Error: {e}"

    finally:
        conn.close()

    return redirect("/student_complaints")
#==============================
@app.route("/admin/delete_request", methods=["POST"])
def admin_delete_request():
    request_id = request.form.get('request_id')

    conn = get_db_connection()
    cur = conn.cursor()

    try:

        # احذف من الجداول كلها حسب id (أبسط حل)
        cur.execute("DELETE FROM COMPLAINTS WHERE complaint_id = ?", (request_id,))
        cur.execute("DELETE FROM MEDICAL_EXCUSES WHERE Excuse_ID = ?", (request_id,))

        conn.commit()

    except Exception as e:
        conn.rollback()
        return f"Error: {e}"

    finally:
        conn.close()

    return redirect("/admissonn")
#==============================
@app.route("/student_complaints")
def student_complaints():

    if "user_id" not in session:
        return redirect("/login")

    c = get_db_connection()
    c.row_factory = sqlite3.Row
    cur = c.cursor()

    requests = []

    # ===== الشكاوى =====
    cur.execute("""
        SELECT
            complaint_subject AS subject_name,
            Complaint_Text AS details,
            Status AS status,
            submission_date AS created_at,
            'شكوى / تظلم' AS request_type,
            NULL AS attachment,
            Reply_Text AS admin_reply
        FROM COMPLAINTS
        WHERE Student_ID = ?
    """, (session["user_id"],))

    requests.extend(cur.fetchall())

    # ===== الأعذار الطبية =====
    cur.execute("""
        SELECT
            NULL AS subject_name,
            Excuse_Details AS details,
            Status AS status,
            CURRENT_TIMESTAMP AS created_at,
            'عذر طبي' AS request_type,
            Attachment_Path AS attachment,
            NULL AS admin_reply
        FROM MEDICAL_EXCUSES
        WHERE Student_ID = ?
    """, (session["user_id"],))

    requests.extend(cur.fetchall())

    c.close()

    return render_template(
        "student_complaints.html",
        requests=requests
    )
#================================
@app.route("/student_profile/<int:student_id>")
def student_profile(student_id):

    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute("""
        SELECT
            STUDENT.Student_ID,
            STUDENT.Full_Name,
            STUDENT.National_ID,
            STUDENT.Email,
            STUDENT.Avatar,
            DEPARTMENT.Department_Name
        FROM STUDENT
        LEFT JOIN DEPARTMENT
        ON STUDENT.Dept_ID = DEPARTMENT.Department_ID
        WHERE STUDENT.Student_ID = ?
    """, (student_id,))

    user = cur.fetchone()

    conn.close()

    return render_template(
        "student_profile.html",
        user=user
    )
#=================================
@app.route("/upload_photo/<int:student_id>", methods=["POST"])
def upload_photo(student_id):
    file = request.files.get("photo")

    if not file or file.filename == "":
        return "لم يتم اختيار ملف", 400

    # 1. تأمين الاسم وجعله فريداً لمنع التداخل
    filename = secure_filename(f"std_{student_id}_{file.filename}")

    # 2. التأكد من وجود المسار بشكل صحيح
    upload_path = os.path.join("static", "uploads")
    if not os.path.exists(upload_path):
        os.makedirs(upload_path)
    
    full_path = os.path.join(upload_path, filename)
    
    # 3. حفظ الملف
    file.save(full_path)

    # 4. تحديث قاعدة البيانات
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
            UPDATE STUDENT 
            SET Avatar = ? 
            WHERE Student_ID = ?
        """, (filename, student_id))
        conn.commit()
    except Exception as e:
        return f"حدث خطأ أثناء تحديث قاعدة البيانات: {e}"
    finally:
        conn.close()

    # تأكد أن اسم الدالة هنا هو نفس اسم الدالة التي تعرض الملف الشخصي
    return redirect(url_for("student_profile", student_id=student_id))
#==================================
@app.route("/change_password/<int:student_id>", methods=["POST"])
def change_password(student_id):
    new_password = request.form["new_password"]

    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute("""
        UPDATE STUDENT
        SET Password = ?
        WHERE Student_ID = ?
    """, (new_password, student_id))

    conn.commit()
    conn.close()

    return redirect(f"/student/{student_id}")
#============== logout=============


@app.route("/logout")
def logout():

    session.clear()

    return redirect("/login")
#===================
if __name__ == "__main__":
    init_db()
    app.run(debug=True)