from flask import Flask, request, jsonify
import mysql.connector
from flask_cors import CORS
import json
import logging
from datetime import datetime


app = Flask(__name__)
CORS(app, 
     resources={
         r"/*": {
             "origins": ["http://127.0.0.1:5500", "http://localhost:5500", "http://127.0.0.1:5000", "http://localhost:5000", "file://"],
             "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
             "allow_headers": ["Content-Type", "Authorization"]
         }
     },
     supports_credentials=False, 
     expose_headers=None,
     max_age=None
)



logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)


def get_db_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="abdo.123",
        database="courses_db"
    )

@app.route('/login', methods=['POST'])
def login():
    try:
        data = request.get_json()
        
        if not data or 'student_code' not in data:
            return jsonify({'error': 'كود الطالب مطلوب'}), 400

        db = get_db_connection()
        cursor = db.cursor(dictionary=True)
        
        cursor.execute("SELECT * FROM students WHERE student_code = %s", (data['student_code'],))
        student = cursor.fetchone()
        
        if not student:
            return jsonify({'error': 'كود الطالب غير صحيح'}), 404
            
        return jsonify({
            'message': 'تم تسجيل الدخول بنجاح',
            'student': student
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        cursor.close()
        db.close()

# ============== Helper Functions ==============
def _build_cors_preflight_response():
    response = jsonify({'message': 'Preflight Request Accepted'})
    response.headers.add("Access-Control-Allow-Origin", "*")
    response.headers.add("Access-Control-Allow-Headers", "*")
    response.headers.add("Access-Control-Allow-Methods", "*")
    return response

def _corsify_actual_response(response):
    response.headers.add("Access-Control-Allow-Origin", "*")
    return response

# ============== تهيئة قاعدة البيانات ==============
@app.route('/init_db', methods=['POST', 'OPTIONS'])
def init_db():
    if request.method == 'OPTIONS':
        return _build_cors_preflight_response()
    
    try:
        db = get_db_connection()
        cursor = db.cursor()
        
        # إنشاء جدول الطلاب
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS students (
            id INT AUTO_INCREMENT PRIMARY KEY,
            student_code VARCHAR(50) NOT NULL UNIQUE,
            full_name VARCHAR(255) NOT NULL,
            stage VARCHAR(50) NOT NULL,
            grade VARCHAR(50) NOT NULL,
            age INT NOT NULL,
            email VARCHAR(255) NOT NULL,
            phone VARCHAR(50) NOT NULL,
            guardian_name VARCHAR(255) NOT NULL,
            guardian_phone VARCHAR(50) NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """)
        
        # إنشاء جدول أجزاء الكورس
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS course_parts (
            id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(50) NOT NULL
        )
        """)
        
        # إدراج أجزاء الكورس الأساسية
        cursor.execute("""
        INSERT IGNORE INTO course_parts (id, name) VALUES 
        (1, 'الشهر الأول'), (2, 'الشهر الثاني'), (3, 'الشهر الثالث')
        """)
        
        # إنشاء جدول الكورسات
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS courses (
            id INT AUTO_INCREMENT PRIMARY KEY,
            course_name VARCHAR(255) NOT NULL,
            youtube_url VARCHAR(255) NOT NULL,
            description TEXT,
            stage VARCHAR(50) NOT NULL,
            grade VARCHAR(50),
            part_id INT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (part_id) REFERENCES course_parts(id)
        )
        """)
        
        # إنشاء جدول الامتحانات
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS exams (
            id INT AUTO_INCREMENT PRIMARY KEY,
            exam_name VARCHAR(255) NOT NULL,
            part_id INT NOT NULL,
            stage VARCHAR(50) NOT NULL,
            grade VARCHAR(50),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (part_id) REFERENCES course_parts(id)
        )
        """)
        
        # إنشاء جدول أسئلة الامتحانات
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS exam_questions (
            id INT AUTO_INCREMENT PRIMARY KEY,
            exam_id INT NOT NULL,
            question_text TEXT NOT NULL,
            options JSON NOT NULL,
            correct_answer INT NOT NULL,
            FOREIGN KEY (exam_id) REFERENCES exams(id) ON DELETE CASCADE
        )
        ALTER TABLE exams ADD COLUMN duration_minutes INT NOT NULL DEFAULT 30;
        """)
        cursor.execute("""
    CREATE TABLE IF NOT EXISTS assignment_results (
        id INT AUTO_INCREMENT PRIMARY KEY,
        student_code VARCHAR(50) NOT NULL,
        assignment_id INT NOT NULL,
        assignment_name VARCHAR(255) NOT NULL,
        total_questions INT NOT NULL,
        correct_answers INT NOT NULL,
        score DECIMAL(5,2) NOT NULL,
        submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (assignment_id) REFERENCES assignments(id) ON DELETE CASCADE
    )
    """)
     
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS assignments (
            id INT AUTO_INCREMENT PRIMARY KEY,
            assignment_name VARCHAR(255) NOT NULL,
            part_id INT NOT NULL,
            stage VARCHAR(50) NOT NULL,
            grade VARCHAR(50),
            description TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (part_id) REFERENCES course_parts(id)
        )
        """)

        # إنشاء جدول أسئلة الواجبات
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS assignment_questions (
            id INT AUTO_INCREMENT PRIMARY KEY,
            assignment_id INT NOT NULL,
            question_text TEXT NOT NULL,
            options JSON NOT NULL,
            correct_answer INT NOT NULL,
            FOREIGN KEY (assignment_id) REFERENCES assignments(id) ON DELETE CASCADE
        )
        """)
        # إنشاء جدول نتائج الامتحانات
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS exam_results (
            id INT AUTO_INCREMENT PRIMARY KEY,
            student_id INT NOT NULL,
            student_code VARCHAR(50) NOT NULL,
            exam_id INT NOT NULL,
            exam_name VARCHAR(255) NOT NULL,
            total_questions INT NOT NULL,
            correct_answers INT NOT NULL,
            score DECIMAL(5,2) NOT NULL,
            submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE,
            FOREIGN KEY (exam_id) REFERENCES exams(id) ON DELETE CASCADE
        )
        """)
        db.commit()
        response = jsonify({'message': 'تم تهيئة قاعدة البيانات بنجاح'})
        return _corsify_actual_response(response)
    except Exception as e:
        logger.error(f"خطأ في تهيئة قاعدة البيانات: {str(e)}")
        return jsonify({'error': str(e)}), 500
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'db' in locals():
            db.close()

        # في دالة تهيئة قاعدة البيانات
def init_db():
    conn = get_db_connection()
    
    # إنشاء جدول الواجبات إذا لم يكن موجوداً
    conn.execute('''
        CREATE TABLE IF NOT EXISTS assignments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            description TEXT,
            part_id INTEGER NOT NULL,
            stage TEXT NOT NULL,
            grade TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # إنشاء جدول أسئلة الواجبات إذا لم يكن موجوداً
    conn.execute('''
        CREATE TABLE IF NOT EXISTS assignment_questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            assignment_id INTEGER NOT NULL,
            question_text TEXT NOT NULL,
            option1 TEXT NOT NULL,
            option2 TEXT NOT NULL,
            option3 TEXT,
            option4 TEXT,
            option5 TEXT,
            correct_option INTEGER NOT NULL,
            question_order INTEGER NOT NULL,
            FOREIGN KEY (assignment_id) REFERENCES assignments(id) ON DELETE CASCADE
        )
    ''')
    
    conn.commit()
    conn.close()

# ============== طلاب ==============
@app.route('/students', methods=['GET'])
def get_students():
    try:
        stage = request.args.get('stage', default=None)
        grade = request.args.get('grade', default=None)
        query = request.args.get('q', default=None)

        db = get_db_connection()
        cursor = db.cursor(dictionary=True)

        sql = "SELECT * FROM students WHERE 1=1"
        params = []
        if stage and stage != 'all':
            sql += " AND stage = %s"
            params.append(stage)
        if grade and grade != 'all':
            sql += " AND grade = %s"
            params.append(grade)
        if query:
            sql += " AND full_name LIKE %s"
            params.append(f"%{query}%")

        sql += " ORDER BY full_name ASC"
        cursor.execute(sql, params)
        students = cursor.fetchall()
        return jsonify(students)
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        cursor.close()
        db.close()

@app.route('/add_student', methods=['POST'])
def add_student():
    try:
        data = request.json
        required_fields = ['student_code', 'full_name', 'stage', 'grade', 'age', 
                         'email', 'phone', 'guardian_name', 'guardian_phone']
        
        for field in required_fields:
            if not data.get(field):
                return jsonify({'error': f'حقل {field} مطلوب'}), 400

        db = get_db_connection()
        cursor = db.cursor()
        
        query = """
        INSERT INTO students 
        (student_code, full_name, stage, grade, age, email, phone, guardian_name, guardian_phone)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        values = (
            data['student_code'],
            data['full_name'],
            data['stage'],
            data['grade'],
            data['age'],
            data['email'],
            data['phone'],
            data['guardian_name'],
            data['guardian_phone']
        )
        
        cursor.execute(query, values)
        db.commit()
        return jsonify({'message': 'تمت إضافة الطالب بنجاح'}), 201
    except mysql.connector.Error as err:
        return jsonify({'error': f'خطأ في قاعدة البيانات: {err}'}), 500
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        cursor.close()
        db.close()

@app.route('/edit_student/<int:student_id>', methods=['PUT'])
def edit_student(student_id):
    try:
        data = request.json
        required_fields = ['full_name', 'stage', 'grade', 'age', 'email', 
                         'phone', 'guardian_name', 'guardian_phone']
        
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'حقل {field} مطلوب'}), 400

        db = get_db_connection()
        cursor = db.cursor()
        
        query = """
        UPDATE students
        SET full_name = %s,
            stage = %s,
            grade = %s,
            age = %s,
            email = %s,
            phone = %s,
            guardian_name = %s,
            guardian_phone = %s
        WHERE id = %s
        """
        values = (
            data['full_name'],
            data['stage'],
            data['grade'],
            data['age'],
            data['email'],
            data['phone'],
            data['guardian_name'],
            data['guardian_phone'],
            student_id
        )
        
        cursor.execute(query, values)
        db.commit()
        
        if cursor.rowcount == 0:
            return jsonify({'error': 'لا يوجد طالب بهذا الرقم'}), 404
            
        return jsonify({'message': 'تم تعديل بيانات الطالب بنجاح'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        cursor.close()
        db.close()

@app.route('/delete_student/<int:student_id>', methods=['DELETE'])
def delete_student(student_id):
    try:
        db = get_db_connection()
        cursor = db.cursor()
        
        cursor.execute("DELETE FROM students WHERE id = %s", (student_id,))
        db.commit()
        
        if cursor.rowcount == 0:
            return jsonify({'error': 'لا يوجد طالب بهذا الرقم'}), 404
            
        return jsonify({'message': 'تم حذف الطالب بنجاح'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        cursor.close()
        db.close()

# ============== كورسات ==============
@app.route('/course_parts', methods=['GET'])
def get_course_parts():
    try:
        db = get_db_connection()
        cursor = db.cursor(dictionary=True)
        cursor.execute("SELECT * FROM course_parts")
        parts = cursor.fetchall()
        return jsonify(parts)
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        cursor.close()
        db.close()

@app.route('/student_courses/<student_code>', methods=['GET'])
def get_student_courses(student_code):
    try:
        db = get_db_connection()
        cursor = db.cursor(dictionary=True)

        # جلب بيانات الطالب
        cursor.execute(
            "SELECT * FROM students WHERE student_code = %s",
            (student_code,)
        )
        student = cursor.fetchone()

        if not student:
            return jsonify({
                'success': False,
                'error': 'كود الطالب غير صحيح'
            }), 404

        # جلب الكورسات المناسبة للطالب
        query = """
        SELECT c.*, p.name as part_name 
        FROM courses c
        JOIN course_parts p ON c.part_id = p.id
        WHERE (c.stage = %s OR c.stage = 'عام')
        AND (c.grade IS NULL OR c.grade = %s)
        ORDER BY c.part_id, c.id
        """
        cursor.execute(query, (student['stage'], student['grade']))
        courses = cursor.fetchall()

        # تنظيم الكورسات حسب الأشهر
        organized_courses = {}
        for course in courses:
            part_name = course['part_name']
            if part_name not in organized_courses:
                organized_courses[part_name] = []
            organized_courses[part_name].append(course)

        cursor.close()
        db.close()

        return jsonify({
            'success': True,
            'student': student,
            'courses_by_part': organized_courses
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/courses', methods=['GET'])
def get_courses():
    try:
        stage = request.args.get('stage')
        grade = request.args.get('grade')
        part_id = request.args.get('part_id')
        search = request.args.get('q')
        
        db = get_db_connection()
        cursor = db.cursor(dictionary=True)
        
        query = """
        SELECT c.*, p.name as part_name 
        FROM courses c
        JOIN course_parts p ON c.part_id = p.id
        WHERE 1=1
        """
        params = []
        
        if stage and stage != 'all':
            query += " AND (c.stage = %s OR c.stage = 'عام')"
            params.append(stage)
            
        if grade and grade != 'all':
            query += " AND (c.grade = %s OR c.grade IS NULL)"
            params.append(grade)
            
        if part_id and part_id != 'all':
            query += " AND c.part_id = %s"
            params.append(part_id)

        if search:
            query += " AND c.course_name LIKE %s"
            params.append(f"%{search}%")
        
        cursor.execute(query, params)
        courses = cursor.fetchall()
        return jsonify(courses)
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        cursor.close()
        db.close()

@app.route('/add_course', methods=['POST'])
def add_course():
    try:
        data = request.json
        required_fields = ['course_name', 'youtube_url', 'stage', 'part_id']
        
        for field in required_fields:
            if not data.get(field):
                return jsonify({'error': f'حقل {field} مطلوب'}), 400

        db = get_db_connection()
        cursor = db.cursor()
        
        grades = data.get('grades', [])
        if data['stage'] != 'عام' and not grades:
            return jsonify({'error': 'يجب تحديد صف واحد على الأقل'}), 400
        
        if data['stage'] == 'عام':
            query = """
            INSERT INTO courses 
            (course_name, youtube_url, description, stage, grade, part_id)
            VALUES (%s, %s, %s, %s, NULL, %s)
            """
            values = (
                data['course_name'],
                data['youtube_url'],
                data.get('description', ''),
                data['stage'],
                data['part_id']
            )
            cursor.execute(query, values)
        else:
            for grade in grades:
                query = """
                INSERT INTO courses 
                (course_name, youtube_url, description, stage, grade, part_id)
                VALUES (%s, %s, %s, %s, %s, %s)
                """
                values = (
                    data['course_name'],
                    data['youtube_url'],
                    data.get('description', ''),
                    data['stage'],
                    grade,
                    data['part_id']
                )
                cursor.execute(query, values)
        
        db.commit()
        return jsonify({'message': 'تمت إضافة الكورس بنجاح'}), 201
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        cursor.close()
        db.close()

@app.route('/get_courses_by_student', methods=['POST'])
def get_courses_by_student():
    try:
        data = request.json
        stage = data.get('stage')
        grade = data.get('grade')  # ممكن يبقى None لو المرحلة "عام"

        db = get_db_connection()
        cursor = db.cursor(dictionary=True)

        # الاستعلام حسب المرحلة والصف
        if stage == 'عام':
            query = """
                SELECT * FROM courses
                WHERE stage = %s
            """
            cursor.execute(query, (stage,))
        else:
            query = """
                SELECT * FROM courses
                WHERE stage = %s AND grade = %s
            """
            cursor.execute(query, (stage, grade))

        courses = cursor.fetchall()

        # نجمع الكورسات حسب الشهر
        courses_by_month = {}
        for course in courses:
            if course['release_date']:  # تأكد انه في تاريخ
                month = course['release_date'].strftime('%B')  # اسم الشهر بالإنجليزي
            else:
                month = 'غير معروف'

            if month not in courses_by_month:
                courses_by_month[month] = []

            courses_by_month[month].append({
                'id': course['id'],
                'course_name': course['course_name'],
                'youtube_url': course['youtube_url'],
                'description': course['description'],
                'stage': course['stage'],
                'grade': course['grade'],
                'part_id': course['part_id']
            })

        return jsonify(courses_by_month), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        cursor.close()
        db.close()

@app.route('/delete_course/<int:course_id>', methods=['DELETE'])
def delete_course(course_id):
    try:
        db = get_db_connection()
        cursor = db.cursor()
        
        cursor.execute("DELETE FROM courses WHERE id = %s", (course_id,))
        db.commit()
        
        if cursor.rowcount == 0:
            return jsonify({'error': 'لا يوجد كورس بهذا الرقم'}), 404
            
        return jsonify({'message': 'تم حذف الكورس بنجاح'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        cursor.close()
        db.close()

# ============== امتحانات ==============
@app.route('/check_exam_exists', methods=['POST'])
def check_exam_exists():
    try:
        data = request.json
        part_id = data.get('part_id')
        stage = data.get('stage')
        grade = data.get('grade') if data.get('grade') else None

        db = get_db_connection()
        cursor = db.cursor(dictionary=True)
        
        query = """
        SELECT id FROM exams 
        WHERE part_id = %s AND stage = %s 
        AND (grade = %s OR (grade IS NULL AND %s IS NULL))
        """
        cursor.execute(query, (part_id, stage, grade, grade))
        
        exam = cursor.fetchone()
        
        return jsonify({
            'success': True,
            'exists': exam is not None,
            'exam_id': exam['id'] if exam else None
        })
        
    except mysql.connector.Error as err:
        return jsonify({
            'success': False,
            'error': f'خطأ في قاعدة البيانات: {err}'
        }), 500
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
    finally:
        cursor.close()
        db.close()
@app.route('/exams', methods=['GET'])
def get_exams():
    try:
        search = request.args.get('search', '')
        stage = request.args.get('stage', 'all')
        grade = request.args.get('grade', 'all')
        part_id = request.args.get('part_id', 'all')

        db = get_db_connection()
        cursor = db.cursor(dictionary=True)
        
        # بناء الاستعلام الديناميكي
        query = """
        SELECT e.*, p.name as part_name 
        FROM exams e
        JOIN course_parts p ON e.part_id = p.id
        WHERE 1=1
        """
        params = []

        if search:
            query += " AND e.exam_name LIKE %s"
            params.append(f"%{search}%")
        
        if stage != 'all':
            query += " AND e.stage = %s"
            params.append(stage)
        
        if grade != 'all':
            query += " AND (e.grade = %s OR (e.grade IS NULL AND %s = 'all'))"
            params.append(grade)
            params.append(grade)
        
        if part_id != 'all':
            query += " AND e.part_id = %s"
            params.append(part_id)
        
        query += " ORDER BY e.created_at DESC"
        
        cursor.execute(query, params)
        exams = cursor.fetchall()
        
        # جلب الأسئلة لكل امتحان
        for exam in exams:
            cursor.execute("""
            SELECT id, question_text, options, correct_answer 
            FROM exam_questions 
            WHERE exam_id = %s
            ORDER BY id
            """, (exam['id'],))
            
            questions = cursor.fetchall()
            
            for question in questions:
                try:
                    if isinstance(question['options'], str):
                        question['options'] = json.loads(question['options'])
                    elif isinstance(question['options'], bytes):
                        question['options'] = json.loads(question['options'].decode('utf-8'))
                except (json.JSONDecodeError, AttributeError) as e:
                    question['options'] = ["خطأ في تحميل الخيارات"]
            
            exam['questions'] = questions
        
        return jsonify({
            'success': True,
            'exams': exams
        })
        
    except mysql.connector.Error as err:
        return jsonify({
            'success': False,
            'error': f'خطأ في قاعدة البيانات: {err}'
        }), 500
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'db' in locals():
            db.close()

@app.route('/exam/<int:exam_id>', methods=['GET'])
def get_exam(exam_id):
    try:
        db = get_db_connection()
        cursor = db.cursor(dictionary=True)
        
        # جلب بيانات الامتحان الأساسية
        cursor.execute("""
        SELECT e.*, p.name as part_name 
        FROM exams e
        JOIN course_parts p ON e.part_id = p.id
        WHERE e.id = %s
        """, (exam_id,))
        
        exam = cursor.fetchone()
        
        if not exam:
            return jsonify({
                'success': False,
                'error': 'الامتحان غير موجود'
            }), 404
        
        # جلب أسئلة الامتحان
        cursor.execute("""
        SELECT id, question_text, options, correct_answer 
        FROM exam_questions 
        WHERE exam_id = %s
        ORDER BY id
        """, (exam_id,))
        
        questions = cursor.fetchall()
        
        # تحويل options من JSON string إلى Python list
        for question in questions:
            try:
                if isinstance(question['options'], str):
                    question['options'] = json.loads(question['options'])
                elif isinstance(question['options'], bytes):
                    question['options'] = json.loads(question['options'].decode('utf-8'))
            except (json.JSONDecodeError, AttributeError) as e:
                question['options'] = ["خطأ في تحميل الخيارات"]
                logger.error(f"Error parsing options: {e}")
        
        exam['questions'] = questions
        
        return jsonify({
            'success': True,
            'exam': exam
        })
    except mysql.connector.Error as err:
        return jsonify({
            'success': False,
            'error': f'خطأ في قاعدة البيانات: {err}'
        }), 500
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'db' in locals():
            db.close()
@app.route('/student_exams/<student_code>', methods=['GET'])
def get_student_exams(student_code):
    try:
        db = get_db_connection()
        cursor = db.cursor(dictionary=True)

        # 1. تحقق من وجود الطالب
        cursor.execute("SELECT * FROM students WHERE student_code = %s", (student_code,))
        student = cursor.fetchone()
        
        if not student:
            return jsonify({
                'success': False,
                'error': 'كود الطالب غير صحيح'
            }), 404

        # 2. جلب الامتحانات المناسبة للطالب
        query = """
        SELECT e.*, p.name as part_name 
        FROM exams e
        JOIN course_parts p ON e.part_id = p.id
        WHERE (e.stage = %s OR e.stage = 'عام')
        AND (e.grade IS NULL OR e.grade = %s)
        ORDER BY e.part_id, e.id
        """
        print(f"البحث عن امتحانات للطالب: {student_code}, المرحلة: {student['stage']}, الصف: {student['grade']}")
        cursor.execute(query, (student['stage'], student['grade']))
        exams = cursor.fetchall()
        print(f"عدد الامتحانات الموجودة: {len(exams)}")

        # 3. تنظيم النتائج
        organized_exams = {}
        for exam in exams:
            part_name = exam['part_name']
            if part_name not in organized_exams:
                organized_exams[part_name] = []
            organized_exams[part_name].append(exam)
        
        print(f"الامتحانات المنظمة: {organized_exams}")

        return jsonify({
            'success': True,
            'exams_by_part': organized_exams
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
    finally:
        cursor.close()
        db.close()

@app.after_request
def after_request(response):
    response.headers.add('Access-Control-Allow-Origin', '*')
    response.headers.add('Access-Control-Allow-Headers', 'Content-Type,Authorization')
    response.headers.add('Access-Control-Allow-Methods', 'GET,PUT,POST,DELETE,OPTIONS')
    response.headers.add('Access-Control-Allow-Credentials', 'true')
    return response

@app.route('/add_exam', methods=['POST', 'OPTIONS'])
def add_exam():
    if request.method == 'OPTIONS':
        return jsonify({'status': 'preflight ok'}), 200
    
    try:
        if not request.is_json:
            return jsonify({'error': 'Request must be JSON'}), 400
            
        data = request.get_json()
        logger.debug(f"Received exam data: {data}")

        # Validate required fields
        required_fields = ['exam_name', 'part_id', 'stage', 'questions']
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'Missing required field: {field}'}), 400

        # Validate questions
        if not isinstance(data['questions'], list) or not data['questions']:
            return jsonify({'error': 'Questions must be a non-empty list'}), 400

        db = None
        cursor = None
        try:
            db = get_db_connection()
            if db is None:
                return jsonify({'error': 'Database connection failed'}), 500
                
            cursor = db.cursor()

            # Insert exam
            add_exam_query = """
            INSERT INTO exams 
            (exam_name, part_id, stage, grade, duration_minutes)
            VALUES (%s, %s, %s, %s, %s)
            """
            exam_values = (
                data['exam_name'],
                data['part_id'],
                data['stage'],
                data.get('grade') if data['stage'] != 'عام' else None,
                data.get('duration_minutes', 60)  # Default 60 minutes
            )
            cursor.execute(add_exam_query, exam_values)
            exam_id = cursor.lastrowid

            # Insert questions
            add_question_query = """
            INSERT INTO exam_questions 
            (exam_id, question_text, options, correct_answer)
            VALUES (%s, %s, %s, %s)
            """
            for question in data['questions']:
                if not all(k in question for k in ['text', 'options', 'correct']):
                    db.rollback()
                    return jsonify({'error': 'Each question must have text, options, and correct answer'}), 400
                
                if question['correct'] < 0 or question['correct'] >= len(question['options']):
                    db.rollback()
                    return jsonify({'error': 'Correct answer index out of range'}), 400
                
                cursor.execute(add_question_query, (
                    exam_id,
                    question['text'],
                    json.dumps(question['options']),
                    question['correct']
                ))

            db.commit()
            return jsonify({
                'success': True,
                'message': 'Exam added successfully',
                'exam_id': exam_id
            }), 201

        except mysql.connector.Error as db_err:
            db.rollback() if db else None
            logger.error(f"Database error: {db_err}")
            return jsonify({'error': f'Database operation failed: {db_err}'}), 500
        finally:
            if cursor:
                cursor.close()
            if db:
                db.close()

    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500
@app.route('/delete_exam/<int:exam_id>', methods=['DELETE'])
def delete_exam(exam_id):
    try:
        db = get_db_connection()
        cursor = db.cursor()
        
        # حذف الأسئلة أولاً بسبب constraint foreign key
        cursor.execute("DELETE FROM exam_questions WHERE exam_id = %s", (exam_id,))
        
        # ثم حذف الامتحان
        cursor.execute("DELETE FROM exams WHERE id = %s", (exam_id,))
        db.commit()
        
        if cursor.rowcount == 0:
            return jsonify({
                'success': False,
                'error': 'لا يوجد امتحان بهذا الرقم'
            }), 404
            
        return jsonify({
            'success': True,
            'message': 'تم حذف الامتحان بنجاح'
        })
    except mysql.connector.Error as err:
        db.rollback()
        return jsonify({
            'success': False,
            'error': f'خطأ في قاعدة البيانات: {err}'
        }), 500
    except Exception as e:
        db.rollback() if 'db' in locals() else None
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
    finally:
        cursor.close() if 'cursor' in locals() else None
        db.close() if 'db' in locals() else None


@app.route('/search_exams', methods=['GET'])
def search_exams():
    try:
        search_query = request.args.get('query', '')
        part_id = request.args.get('part_id', '')
        stage = request.args.get('stage', '')
        grade = request.args.get('grade', '')

        db = get_db_connection()
        cursor = db.cursor(dictionary=True)

        # بناء الاستعلام الديناميكي
        query = """
        SELECT e.*, p.name as part_name 
        FROM exams e
        JOIN course_parts p ON e.part_id = p.id
        WHERE 1=1
        """
        params = []

        if search_query:
            query += " AND e.exam_name LIKE %s"
            params.append(f"%{search_query}%")
        
        if part_id and part_id != 'all':
            query += " AND e.part_id = %s"
            params.append(part_id)
        
        if stage and stage != 'all':
            query += " AND e.stage = %s"
            params.append(stage)
        
        if grade and grade != 'all':
            query += " AND (e.grade = %s OR e.grade IS NULL)"
            params.append(grade)

        query += " ORDER BY e.created_at DESC"

        cursor.execute(query, params)
        exams = cursor.fetchall()

        # جلب الأسئلة لكل امتحان
        for exam in exams:
            cursor.execute("""
            SELECT id, question_text 
            FROM exam_questions 
            WHERE exam_id = %s
            """, (exam['id'],))
            exam['questions'] = cursor.fetchall()

        return jsonify({
            'success': True,
            'exams': exams
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
    finally:
        cursor.close()
        db.close()


@app.route('/add_assignment', methods=['POST', 'OPTIONS'])
def add_assignment():
    if request.method == 'OPTIONS':
        return jsonify({'status': 'preflight ok'}), 200
    
    try:
        if not request.is_json:
            return jsonify({'error': 'Request must be JSON'}), 400
            
        data = request.get_json()
        logger.debug(f"Received assignment data: {data}")

        # Validate required fields
        required_fields = ['assignment_name', 'part_id', 'stage', 'questions']
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'Missing required field: {field}'}), 400

        # Validate questions
        if not isinstance(data['questions'], list) or not data['questions']:
            return jsonify({'error': 'Questions must be a non-empty list'}), 400

        db = None
        cursor = None
        try:
            db = get_db_connection()
            if db is None:
                return jsonify({'error': 'Database connection failed'}), 500
                
            cursor = db.cursor()

            # Insert assignment
            add_assignment_query = """
            INSERT INTO assignments 
            (assignment_name, part_id, stage, grade, description)
            VALUES (%s, %s, %s, %s, %s)
            """
            assignment_values = (
                data['assignment_name'],
                data['part_id'],
                data['stage'],
                data.get('grade') if data['stage'] != 'عام' else None,
                data.get('description', '')
            )
            cursor.execute(add_assignment_query, assignment_values)
            assignment_id = cursor.lastrowid

            # Insert questions
            add_question_query = """
            INSERT INTO assignment_questions 
            (assignment_id, question_text, options, correct_answer)
            VALUES (%s, %s, %s, %s)
            """
            for question in data['questions']:
                if not all(k in question for k in ['text', 'options', 'correct']):
                    db.rollback()
                    return jsonify({'error': 'Each question must have text, options, and correct answer'}), 400
                
                if question['correct'] < 0 or question['correct'] >= len(question['options']):
                    db.rollback()
                    return jsonify({'error': 'Correct answer index out of range'}), 400
                
                cursor.execute(add_question_query, (
                    assignment_id,
                    question['text'],
                    json.dumps(question['options']),
                    question['correct']
                ))

            db.commit()
            return jsonify({
                'success': True,
                'message': 'Assignment added successfully',
                'assignment_id': assignment_id
            }), 201

        except mysql.connector.Error as db_err:
            db.rollback() if db else None
            logger.error(f"Database error: {db_err}")
            return jsonify({'error': f'Database operation failed: {db_err}'}), 500
        finally:
            if cursor:
                cursor.close()
            if db:
                db.close()

    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/delete_assignment/<int:assignment_id>', methods=['DELETE'])
def delete_assignment(assignment_id):
    try:
        db = get_db_connection()
        cursor = db.cursor()
        
        # حذف الأسئلة أولاً بسبب constraint foreign key
        cursor.execute("DELETE FROM assignment_questions WHERE assignment_id = %s", (assignment_id,))
        
        # ثم حذف الوجبة
        cursor.execute("DELETE FROM assignments WHERE id = %s", (assignment_id,))
        db.commit()
        
        if cursor.rowcount == 0:
            return jsonify({
                'success': False,
                'error': 'لا يوجد وجبة بهذا الرقم'
            }), 404
            
        return jsonify({
            'success': True,
            'message': 'تم حذف الوجبة بنجاح'
        })
    except mysql.connector.Error as err:
        db.rollback()
        return jsonify({
            'success': False,
            'error': f'خطأ في قاعدة البيانات: {err}'
        }), 500
    except Exception as e:
        db.rollback() if 'db' in locals() else None
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
    finally:
        cursor.close() if 'cursor' in locals() else None
        db.close() if 'db' in locals() else None

@app.route('/student_assignments/<student_code>', methods=['GET'])
def get_student_assignments(student_code):
    try:
        db = get_db_connection()
        cursor = db.cursor(dictionary=True)

        # 1. تحقق من وجود الطالب
        cursor.execute("SELECT * FROM students WHERE student_code = %s", (student_code,))
        student = cursor.fetchone()
        
        if not student:
            return jsonify({
                'success': False,
                'error': 'كود الطالب غير صحيح'
            }), 404

        # 2. جلب الوجبات المناسبة للطالب
        query = """
        SELECT a.*, p.name as part_name 
        FROM assignments a
        JOIN course_parts p ON a.part_id = p.id
        WHERE (a.stage = %s OR a.stage = 'عام')
        AND (a.grade IS NULL OR a.grade = %s)
        ORDER BY a.part_id, a.id
        """
        cursor.execute(query, (student['stage'], student['grade']))
        assignments = cursor.fetchall()

        # 3. تنظيم النتائج
        organized_assignments = {}
        for assignment in assignments:
            part_name = assignment['part_name']
            if part_name not in organized_assignments:
                organized_assignments[part_name] = []
            organized_assignments[part_name].append(assignment)

        return jsonify({
            'success': True,
            'assignments_by_part': organized_assignments
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
    finally:
        cursor.close()
        db.close()


@app.route('/get_tables', methods=['GET'])
def get_tables():
    try:
        db = get_db_connection()
        cursor = db.cursor(dictionary=True)
        
        # جلب أسماء الجداول
        cursor.execute("SHOW TABLES")
        tables = cursor.fetchall()
        
        tables_data = []
        for table in tables:
            table_name = list(table.values())[0]
            
            # جلب أعمدة كل جدول
            cursor.execute(f"DESCRIBE {table_name}")
            columns = cursor.fetchall()
            
            # جلب عدد الصفوف في كل جدول
            cursor.execute(f"SELECT COUNT(*) as count FROM {table_name}")
            row_count = cursor.fetchone()['count']
            
            tables_data.append({
                'name': table_name,
                'columns': columns,
                'row_count': row_count
            })
        
        return jsonify({
            'success': True,
            'tables': tables_data
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        cursor.close()
        db.close()

@app.route('/create_test_data', methods=['POST'])
def create_test_data():
    try:
        db = get_db_connection()
        cursor = db.cursor()
        
        # 1. إنشاء طالب تجريبي
        test_student = {
            'student_code': 'TEST001',
            'full_name': 'طالب تجريبي',
            'stage': 'ثانوي',
            'grade': 'الصف الأول الثانوي',
            'age': 16,
            'email': 'test@example.com',
            'phone': '01234567890',
            'guardian_name': 'ولي الأمر',
            'guardian_phone': '01234567891'
        }
        
        # حذف الطالب إذا كان موجود مسبقاً
        cursor.execute("DELETE FROM students WHERE student_code = %s", (test_student['student_code'],))
        
        # إدراج الطالب الجديد
        cursor.execute("""
        INSERT INTO students 
        (student_code, full_name, stage, grade, age, email, phone, guardian_name, guardian_phone)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            test_student['student_code'],
            test_student['full_name'],
            test_student['stage'],
            test_student['grade'],
            test_student['age'],
            test_student['email'],
            test_student['phone'],
            test_student['guardian_name'],
            test_student['guardian_phone']
        ))
        
        # 2. إنشاء امتحان تجريبي
        cursor.execute("DELETE FROM exam_questions WHERE exam_id IN (SELECT id FROM exams WHERE exam_name = 'امتحان تجريبي')")
        cursor.execute("DELETE FROM exams WHERE exam_name = 'امتحان تجريبي'")
        
        # إدراج الامتحان
        cursor.execute("""
        INSERT INTO exams (exam_name, part_id, stage, grade, duration_minutes)
        VALUES (%s, %s, %s, %s, %s)
        """, ('امتحان تجريبي', 1, 'ثانوي', 'الصف الأول الثانوي', 30))
        
        exam_id = cursor.lastrowid
        
        # إدراج الأسئلة
        questions = [
            {
                'text': 'ما هو 2 + 2؟',
                'options': ['3', '4', '5', '6'],
                'correct': 1
            },
            {
                'text': 'ما هو لون السماء؟',
                'options': ['أحمر', 'أزرق', 'أخضر', 'أصفر'],
                'correct': 1
            },
            {
                'text': 'كم عدد أيام الأسبوع؟',
                'options': ['5', '6', '7', '8'],
                'correct': 2
            }
        ]
        
        for question in questions:
            cursor.execute("""
            INSERT INTO exam_questions (exam_id, question_text, options, correct_answer)
            VALUES (%s, %s, %s, %s)
            """, (
                exam_id,
                question['text'],
                json.dumps(question['options']),
                question['correct']
            ))
        
        db.commit()
        
        return jsonify({
            'success': True,
            'message': 'تم إنشاء البيانات التجريبية بنجاح',
            'student': test_student,
            'exam_id': exam_id
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'db' in locals():
            db.close()

@app.route('/create_test_student', methods=['POST'])
def create_test_student():
    try:
        db = get_db_connection()
        cursor = db.cursor()
        
        # إنشاء طالب تجريبي
        test_student = {
            'student_code': 'TEST001',
            'full_name': 'طالب تجريبي',
            'stage': 'ثانوي',
            'grade': 'الصف الأول الثانوي',
            'age': 16,
            'email': 'test@example.com',
            'phone': '01234567890',
            'guardian_name': 'ولي الأمر',
            'guardian_phone': '01234567891'
        }
        
        # حذف الطالب إذا كان موجود مسبقاً
        cursor.execute("DELETE FROM students WHERE student_code = %s", (test_student['student_code'],))
        
        # إدراج الطالب الجديد
        query = """
        INSERT INTO students 
        (student_code, full_name, stage, grade, age, email, phone, guardian_name, guardian_phone)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        values = (
            test_student['student_code'],
            test_student['full_name'],
            test_student['stage'],
            test_student['grade'],
            test_student['age'],
            test_student['email'],
            test_student['phone'],
            test_student['guardian_name'],
            test_student['guardian_phone']
        )
        
        cursor.execute(query, values)
        db.commit()
        
        return jsonify({
            'success': True,
            'message': 'تم إنشاء الطالب التجريبي بنجاح',
            'student': test_student
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'db' in locals():
            db.close()

@app.route('/debug_exams', methods=['GET'])
def debug_exams():
    try:
        db = get_db_connection()
        cursor = db.cursor(dictionary=True)
        
        # جلب جميع الامتحانات
        cursor.execute("SELECT * FROM exams")
        all_exams = cursor.fetchall()
        
        # جلب جميع الطلاب
        cursor.execute("SELECT * FROM students")
        all_students = cursor.fetchall()
        
        # جلب أجزاء الكورس
        cursor.execute("SELECT * FROM course_parts")
        course_parts = cursor.fetchall()
        
        return jsonify({
            'success': True,
            'all_exams': all_exams,
            'all_students': all_students,
            'course_parts': course_parts
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'db' in locals():
            db.close()

@app.route('/check_exam_status', methods=['POST'])
def check_exam_status():
    try:
        data = request.json
        student_code = data.get('student_code')
        exam_id = data.get('exam_id')
        
        if not student_code or not exam_id:
            return jsonify({'success': False, 'error': 'كود الطالب ومعرف الامتحان مطلوبان'}), 400
        
        db = get_db_connection()
        cursor = db.cursor(dictionary=True)
        
        # البحث عن نتيجة الامتحان
        cursor.execute("""
        SELECT score, submitted_at 
        FROM exam_results 
        WHERE student_code = %s AND exam_id = %s
        ORDER BY submitted_at DESC
        LIMIT 1
        """, (student_code, exam_id))
        
        result = cursor.fetchone()
        
        if result:
            return jsonify({
                'success': True,
                'completed': True,
                'score': result['score'],
                'submitted_at': result['submitted_at'].isoformat() if result['submitted_at'] else None
            })
        else:
            return jsonify({
                'success': True,
                'completed': False
            })
            
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'db' in locals():
            db.close()

@app.route('/save_exam_result', methods=['POST'])
def save_exam_result():
    try:
        data = request.json
        print(f"بيانات النتيجة المستلمة: {data}")  # إضافة طباعة للت debugging
        
        # التحقق من الحقول المطلوبة
        required_fields = ['student_code', 'exam_id', 'exam_name', 
                          'total_questions', 'correct_answers', 'score']
        for field in required_fields:
            if field not in data:
                return jsonify({'success': False, 'error': f'حقل {field} مطلوب'}), 400

        db = get_db_connection()
        cursor = db.cursor()
        
        # الحصول على student_id من student_code
        cursor.execute("SELECT id FROM students WHERE student_code = %s", (data['student_code'],))
        student = cursor.fetchone()
        
        if not student:
            print("كود الطالب غير موجود في قاعدة البيانات")
            return jsonify({'success': False, 'error': 'كود الطالب غير صحيح'}), 404
        
        student_id = student[0]
        print(f"تم العثور على الطالب: ID = {student_id}")
        
        # التحقق من وجود الامتحان
        cursor.execute("SELECT id FROM exams WHERE id = %s", (data['exam_id'],))
        exam = cursor.fetchone()
        
        if not exam:
            print("الامتحان غير موجود في قاعدة البيانات")
            return jsonify({'success': False, 'error': 'الامتحان غير موجود'}), 404
        
        # إدخال نتيجة الامتحان
        query = """
        INSERT INTO exam_results 
        (student_id, student_code, exam_id, exam_name, total_questions, correct_answers, score)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        """
        values = (
            student_id,
            data['student_code'],
            data['exam_id'],
            data['exam_name'],
            data['total_questions'],
            data['correct_answers'],
            data['score']
        )
        
        print(f"تنفيذ الاستعلام: {query} مع القيم: {values}")
        cursor.execute(query, values)
        db.commit()
        
        print("تم حفظ النتيجة بنجاح")
        return jsonify({
            'success': True,
            'message': 'تم حفظ نتيجة الامتحان بنجاح'
        })
        
    except mysql.connector.Error as err:
        print(f"خطأ في قاعدة البيانات: {err}")
        db.rollback() if 'db' in locals() else None
        return jsonify({
            'success': False,
            'error': f'خطأ في قاعدة البيانات: {err}'
        }), 500
    except Exception as e:
        print(f"خطأ غير متوقع: {str(e)}")
        db.rollback() if 'db' in locals() else None
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'db' in locals():
            db.close()

            # ============== نتائج الامتحانات ==============

@app.route('/exam_results', methods=['GET'])
def get_exam_results():
    try:
        student_code = request.args.get('student_code')
        
        if not student_code:
            return jsonify({
                'success': False,
                'error': 'كود الطالب مطلوب'
            }), 400

        db = get_db_connection()
        cursor = db.cursor(dictionary=True)
        
        # جلب نتائج الامتحانات للطالب
        query = """
        SELECT er.*, e.exam_name, e.part_id 
        FROM exam_results er
        JOIN exams e ON er.exam_id = e.id
        WHERE er.student_code = %s
        ORDER BY er.submitted_at DESC
        """
        cursor.execute(query, (student_code,))
        results = cursor.fetchall()
        
        return jsonify({
            'success': True,
            'results': results
        })
        
    except mysql.connector.Error as err:
        return jsonify({
            'success': False,
            'error': f'خطأ في قاعدة البيانات: {err}'
        }), 500
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'db' in locals():
            db.close()
# ============== التحقق من حالة الامتحان (للطلبات GET) ==============
@app.route('/check_exam_status_get/<student_code>/<int:exam_id>', methods=['GET'])
def check_exam_status_get(student_code, exam_id):
    try:
        db = get_db_connection()
        cursor = db.cursor(dictionary=True)
        
        # البحث عن نتيجة الامتحان
        cursor.execute("""
        SELECT score, submitted_at 
        FROM exam_results 
        WHERE student_code = %s AND exam_id = %s
        ORDER BY submitted_at DESC
        LIMIT 1
        """, (student_code, exam_id))
        
        result = cursor.fetchone()
        
        if result:
            return jsonify({
                'success': True,
                'completed': True,
                'score': result['score'],
                'submitted_at': result['submitted_at'].isoformat() if result['submitted_at'] else None
            })
        else:
            return jsonify({
                'success': True,
                'completed': False
            })
            
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'db' in locals():
            db.close()

@app.route('/assignments', methods=['GET'])
def get_assignments():
    try:
        stage = request.args.get('stage')
        grade = request.args.get('grade')
        search = request.args.get('q')

        db = get_db_connection()
        cursor = db.cursor(dictionary=True)

        query = """
        SELECT a.*, p.name as part_name
        FROM assignments a
        JOIN course_parts p ON a.part_id = p.id
        WHERE 1=1
        """
        params = []

        if stage and stage != 'all':
            query += " AND (a.stage = %s OR a.stage = 'عام')"
            params.append(stage)

        if grade and grade != 'all':
            query += " AND (a.grade = %s OR a.grade IS NULL)"
            params.append(grade)

        if search:
            query += " AND a.assignment_name LIKE %s"
            params.append(f"%{search}%")

        query += " ORDER BY a.created_at DESC"

        cursor.execute(query, params)
        assignments = cursor.fetchall()

        # جلب عدد الأسئلة لكل واجب
        for assignment in assignments:
            cursor.execute("""
            SELECT COUNT(*) as questions_count
            FROM assignment_questions
            WHERE assignment_id = %s
            """, (assignment['id'],))
            questions_count = cursor.fetchone()
            assignment['questions_count'] = questions_count['questions_count'] if questions_count else 0

        return jsonify({'success': True, 'assignments': assignments})
        
    except mysql.connector.Error as err:
        return jsonify({
            'success': False,
            'error': f'خطأ في قاعدة البيانات: {err}'
        }), 500
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'db' in locals():
            db.close()

@app.route('/assignment/<int:assignment_id>', methods=['GET'])
def get_assignment(assignment_id):
    try:
        db = get_db_connection()
        cursor = db.cursor(dictionary=True)
        
        # جلب بيانات الواجب الأساسية
        cursor.execute("""
        SELECT a.*, p.name as part_name 
        FROM assignments a
        JOIN course_parts p ON a.part_id = p.id
        WHERE a.id = %s
        """, (assignment_id,))
        
        assignment = cursor.fetchone()
        
        if not assignment:
            return jsonify({
                'success': False,
                'error': 'الواجب غير موجود'
            }), 404
        
        # جلب أسئلة الواجب
        cursor.execute("""
        SELECT id, question_text, options, correct_answer 
        FROM assignment_questions 
        WHERE assignment_id = %s
        ORDER BY id
        """, (assignment_id,))
        
        questions = cursor.fetchall()
        
        # تحويل options من JSON string إلى Python list
        for question in questions:
            try:
                if isinstance(question['options'], str):
                    question['options'] = json.loads(question['options'])
                elif isinstance(question['options'], bytes):
                    question['options'] = json.loads(question['options'].decode('utf-8'))
            except (json.JSONDecodeError, AttributeError) as e:
                question['options'] = ["خطأ في تحميل الخيارات"]
        
        # إضافة خاصية duration_minutes إذا لم تكن موجودة
        if 'duration_minutes' not in assignment:
            assignment['duration_minutes'] = 30  # قيمة افتراضية
            
        # إعادة هيكلة البيانات لتتناسب مع ما تتوقعه الصفحة
        assignment_data = {
            'id': assignment['id'],
            'name': assignment['assignment_name'],
            'description': assignment.get('description', ''),
            'duration_minutes': assignment.get('duration_minutes', 30),
            'questions': questions
        }
        
        return jsonify({
            'success': True,
            'assignment': assignment_data
        })
        
    except mysql.connector.Error as err:
        return jsonify({
            'success': False,
            'error': f'خطأ في قاعدة البيانات: {err}'
        }), 500
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'db' in locals():
            db.close()

@app.route('/check_assignment_status_get/<student_code>/<int:assignment_id>', methods=['GET'])
def check_assignment_status_get(student_code, assignment_id):
    try:
        db = get_db_connection()
        cursor = db.cursor(dictionary=True)
        
        # البحث عن نتيجة الواجب
        cursor.execute("""
        SELECT score, submitted_at 
        FROM assignment_results 
        WHERE student_code = %s AND assignment_id = %s
        ORDER BY submitted_at DESC
        LIMIT 1
        """, (student_code, assignment_id))
        
        result = cursor.fetchone()
        
        if result:
            return jsonify({
                'success': True,
                'submitted': True,
                'grade': result['score'],
                'submitted_at': result['submitted_at'].isoformat() if result['submitted_at'] else None
            })
        else:
            return jsonify({
                'success': True,
                'submitted': False
            })
            
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'db' in locals():
            db.close()

@app.route('/submit_assignment', methods=['POST'])
def submit_assignment():
    try:
        data = request.json
        
        # التحقق من الحقول المطلوبة
        required_fields = ['student_code', 'assignment_id', 'answers']
        for field in required_fields:
            if field not in data:
                return jsonify({'success': False, 'error': f'حقل {field} مطلوب'}), 400

        db = get_db_connection()
        cursor = db.cursor(dictionary=True)
        
        # جلب الواجب والأسئلة
        cursor.execute("SELECT * FROM assignments WHERE id = %s", (data['assignment_id'],))
        assignment = cursor.fetchone()
        
        if not assignment:
            return jsonify({'success': False, 'error': 'الواجب غير موجود'}), 404
        
        cursor.execute("SELECT * FROM assignment_questions WHERE assignment_id = %s ORDER BY id", (data['assignment_id'],))
        questions = cursor.fetchall()
        
        # حساب النتيجة
        correct_answers = 0
        total_questions = len(questions)
        
        for i, question in enumerate(questions):
            if i < len(data['answers']) and data['answers'][i] != -1:
                if int(data['answers'][i]) == question['correct_answer']:
                    correct_answers += 1
        
        score = round((correct_answers / total_questions) * 100, 2) if total_questions > 0 else 0
        
        # حفظ النتيجة في جدول assignment_results
        cursor.execute("""
        INSERT INTO assignment_results 
        (student_code, assignment_id, assignment_name, total_questions, correct_answers, score)
        VALUES (%s, %s, %s, %s, %s, %s)
        """, (
            data['student_code'],
            data['assignment_id'],
            assignment['assignment_name'],
            total_questions,
            correct_answers,
            score
        ))
        
        db.commit()
        
        return jsonify({
            'success': True,
            'message': 'تم تسليم الواجب بنجاح',
            'score': score,
            'correct_answers': correct_answers,
            'total_questions': total_questions
        })
        
    except Exception as e:
        db.rollback() if 'db' in locals() else None
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'db' in locals():
            db.close()


        # ============== نتائج الامتحانات ==============
@app.route('/exam_grades', methods=['GET'])
def get_exam_grades():
    try:
        stage = request.args.get('stage', 'all')
        grade = request.args.get('grade', 'all')
        part_id = request.args.get('part_id', 'all')

        db = get_db_connection()
        cursor = db.cursor(dictionary=True)
        
        # بناء الاستعلام الديناميكي
        query = """
        SELECT er.*, s.full_name as student_name, s.stage, s.grade
        FROM exam_results er
        JOIN students s ON er.student_code = s.student_code
        WHERE 1=1
        """
        params = []

        if stage != 'all':
            query += " AND s.stage = %s"
            params.append(stage)
        
        if grade != 'all':
            query += " AND s.grade = %s"
            params.append(grade)
        
        if part_id != 'all':
            query += " AND er.exam_id IN (SELECT id FROM exams WHERE part_id = %s)"
            params.append(part_id)

        query += " ORDER BY s.full_name, er.submitted_at DESC"
        
        cursor.execute(query, params)
        results = cursor.fetchall()
        
        # حساب النسبة المئوية
        for result in results:
            if result['total_questions'] > 0:
                result['percentage'] = round((result['correct_answers'] / result['total_questions']) * 100, 2)
            else:
                result['percentage'] = 0
            result['total'] = result['total_questions']
        
        return jsonify({
            'success': True,
            'grades': results
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'db' in locals():
            db.close()

# ============== نتائج الواجبات ==============
@app.route('/assignment_grades', methods=['GET'])
def get_assignment_grades():
    try:
        stage = request.args.get('stage', 'all')
        grade = request.args.get('grade', 'all')
        part_id = request.args.get('part_id', 'all')

        db = get_db_connection()
        cursor = db.cursor(dictionary=True)
        
        # بناء الاستعلام الديناميكي
        query = """
        SELECT ar.*, s.full_name as student_name, s.stage, s.grade, a.part_id
        FROM assignment_results ar
        JOIN students s ON ar.student_code = s.student_code
        JOIN assignments a ON ar.assignment_id = a.id
        WHERE 1=1
        """
        params = []

        if stage != 'all':
            query += " AND s.stage = %s"
            params.append(stage)
        
        if grade != 'all':
            query += " AND s.grade = %s"
            params.append(grade)
        
        if part_id != 'all':
            query += " AND a.part_id = %s"
            params.append(part_id)

        query += " ORDER BY s.full_name, ar.submitted_at DESC"
        
        cursor.execute(query, params)
        results = cursor.fetchall()
        
        # حساب النسبة المئوية
        for result in results:
            if result['total_questions'] > 0:
                result['percentage'] = round((result['correct_answers'] / result['total_questions']) * 100, 2)
            else:
                result['percentage'] = 0
            result['total'] = result['total_questions']
        
        return jsonify({
            'success': True,
            'grades': results
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'db' in locals():
            db.close()

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)

