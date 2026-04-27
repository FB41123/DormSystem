from flask import render_template, request, redirect, url_for, flash
from flask_login import login_user, login_required, logout_user, current_user
from werkzeug.security import check_password_hash, generate_password_hash
from models import db, User, Student, Attendance

def register_routes(app):
    
    # -----------------------------------------
    # مسارات الدخول والخروج
    # -----------------------------------------
    @app.route('/')
    def home():
        return redirect(url_for('login'))

    @app.route('/login', methods=['GET', 'POST'])
    def login():
        if current_user.is_authenticated:
            if current_user.role == 'admin': return redirect(url_for('admin_dashboard'))
            else: return redirect(url_for('mandoob_dashboard'))

        if request.method == 'POST':
            username = request.form.get('username')
            password = request.form.get('password')
            user = User.query.filter_by(username=username).first()
            
            if user and check_password_hash(user.password, password):
                # نمنع الدخول إذا كان الحساب معطل (is_active = False)
                if not user.is_active:
                    flash('تم تعطيل حسابك. راجع إدارة السكن.', 'error')
                    return render_template('login.html')
                    
                login_user(user)
                if user.role == 'admin': return redirect(url_for('admin_dashboard'))
                else: return redirect(url_for('mandoob_dashboard'))
            else:
                flash('اسم المستخدم أو كلمة المرور غير صحيحة', 'error')
        return render_template('login.html')

    @app.route('/logout')
    @login_required
    def logout():
        logout_user()
        return redirect(url_for('login'))

    # -----------------------------------------
    # لوحة تحكم الإدارة (الرئيسية)
    # -----------------------------------------
    @app.route('/admin')
    @login_required
    def admin_dashboard():
        if current_user.role != 'admin':
            return "غير مصرح لك", 403
        return render_template('admin.html', current_user=current_user)

    # -----------------------------------------
    # إدارة الطلاب (إضافة وعرض)
    # -----------------------------------------
    @app.route('/students', methods=['GET', 'POST'])
    @login_required
    def manage_students():
        if current_user.role != 'admin': return "غير مصرح", 403

        if request.method == 'POST':
            new_student = Student(
                full_name=request.form.get('full_name'),
                apartment_number=int(request.form.get('apartment_number')),
                room_number=int(request.form.get('room_number')),
                status='فعال'
            )
            db.session.add(new_student)
            db.session.commit()
            flash('تم إضافة الطالب بنجاح!', 'success')
            return redirect(url_for('manage_students'))

        all_students = Student.query.all()
        return render_template('students.html', current_user=current_user, students=all_students)

    @app.route('/edit_student/<int:student_id>', methods=['POST'])
    @login_required
    def edit_student(student_id):
        if current_user.role != 'admin': return "غير مصرح", 403

        student = Student.query.get_or_404(student_id)
        student.full_name = request.form.get('full_name')
        student.apartment_number = int(request.form.get('apartment_number'))
        student.room_number = int(request.form.get('room_number'))
        student.status = request.form.get('status')

        db.session.commit()
        flash('تم تحديث بيانات الطالب بنجاح!', 'success')
        return redirect(url_for('manage_students'))

    # -----------------------------------------
    # إدارة الشقق والمناديب (البطاقات)
    # -----------------------------------------
    @app.route('/apartments')
    @login_required
    def manage_apartments():
        if current_user.role != 'admin': return "غير مصرح", 403

        students = Student.query.all()
        apartments_data = {i: {'count': 0, 'mandoob': None} for i in range(2, 13)}
        
        for student in students:
            apt = student.apartment_number
            if apt in apartments_data:
                apartments_data[apt]['count'] += 1
                if student.user_id:
                    user = User.query.get(student.user_id)
                    # نعتبره مندوب الشقة فقط إذا كان نشط
                    if user and user.role == 'mandoob' and user.is_active:
                        apartments_data[apt]['mandoob'] = student
                        
        return render_template('apartments.html', apartments=apartments_data)

    # -----------------------------------------
    # صفحة تفاصيل الشقة المستقلة
    # -----------------------------------------
    @app.route('/apartment/<int:apt_num>')
    @login_required
    def view_apartment(apt_num):
        if current_user.role != 'admin': return "غير مصرح", 403

        students = Student.query.filter_by(apartment_number=apt_num).all()
        mandoob = None
        
        for student in students:
            if student.user_id:
                user = User.query.get(student.user_id)
                if user and user.role == 'mandoob' and user.is_active:
                    mandoob = student
                    break
                    
        return render_template('apartment_details.html', apt_num=apt_num, students=students, mandoob=mandoob)

    # -----------------------------------------
    # مسارات التعيين وسحب الصلاحية (Soft Delete)
    # -----------------------------------------
    @app.route('/assign_mandoob/<int:student_id>', methods=['POST'])
    @login_required
    def assign_mandoob(student_id):
        if current_user.role != 'admin': return "غير مصرح", 403

        student = Student.query.get_or_404(student_id)
        apt_num = student.apartment_number
        
        # منع تعيين طالب مفصول
        if student.status != 'فعال' and student.status != 'نشط':
            flash(f'لا يمكن تعيين الطالب ({student.full_name}) كمندوب لأن حالته: {student.status}', 'error')
            return redirect(url_for('view_apartment', apt_num=apt_num))

        apt_students = Student.query.filter_by(apartment_number=apt_num).all()
        for s in apt_students:
            if s.user_id and s.id != student.id:
                u = User.query.get(s.user_id)
                if u and u.role == 'mandoob' and u.is_active:
                    flash(f'يجب سحب الصلاحية من المندوب الحالي لشقة {apt_num} أولاً.', 'error')
                    return redirect(url_for('view_apartment', apt_num=apt_num))

        username = request.form.get('username')
        password = request.form.get('password')

        existing_user = User.query.filter_by(username=username).first()
        if existing_user and existing_user.id != student.user_id:
            flash('اسم المستخدم محجوز مسبقاً لشخص آخر، الرجاء اختيار اسم آخر.', 'error')
            return redirect(url_for('view_apartment', apt_num=apt_num))

        hashed_password = generate_password_hash(password, method='pbkdf2:sha256')
        
        # إذا كان الطالب عنده حساب أرشيف، نحدثه ونفعله. وإلا ننشئ جديد.
        if student.user_id:
            user = User.query.get(student.user_id)
            user.username = username
            user.password = hashed_password
            user.is_active = True
        else:
            new_user = User(username=username, password=hashed_password, role='mandoob', name=student.full_name)
            db.session.add(new_user)
            db.session.commit()
            student.user_id = new_user.id

        db.session.commit()
        flash(f'تم تعيين {student.full_name} كمندوب بنجاح!', 'success')
        return redirect(url_for('view_apartment', apt_num=apt_num))

    @app.route('/revoke_mandoob/<int:student_id>', methods=['POST'])
    @login_required
    def revoke_mandoob(student_id):
        if current_user.role != 'admin': return "غير مصرح", 403

        student = Student.query.get_or_404(student_id)
        apt_num = student.apartment_number
        
        if student.user_id:
            user = User.query.get(student.user_id)
            if user:
                user.is_active = False # تعطيل بدل الحذف النهائي
                db.session.commit()
                flash(f'تم سحب صلاحيات المندوب من الطالب {student.full_name}. الحساب الآن في الأرشيف.', 'success')
            
        return redirect(url_for('view_apartment', apt_num=apt_num))

    # -----------------------------------------
    # واجهة إدارة المناديب المستقلة (الأرشيف والتحكم)
    # -----------------------------------------
    @app.route('/mandoobs')
    @login_required
    def manage_mandoobs():
        if current_user.role != 'admin': return "غير مصرح", 403
        
        all_mandoobs = User.query.filter_by(role='mandoob').all()
        mandoobs_list = []
        for m in all_mandoobs:
            student = Student.query.filter_by(user_id=m.id).first()
            mandoobs_list.append({'user': m, 'student_info': student})
            
        return render_template('mandoob_management.html', mandoobs=mandoobs_list)

    @app.route('/toggle_mandoob/<int:user_id>')
    @login_required
    def toggle_mandoob(user_id):
        if current_user.role != 'admin': return "غير مصرح", 403
        
        user = User.query.get_or_404(user_id)
        
        if not user.is_active:
            student = Student.query.filter_by(user_id=user.id).first()
            if student:
                apt_students = Student.query.filter_by(apartment_number=student.apartment_number).all()
                for s in apt_students:
                    if s.user_id and s.id != student.id:
                        u = User.query.get(s.user_id)
                        if u and u.role == 'mandoob' and u.is_active:
                            flash(f'لا يمكن تفعيل المندوب ({user.name}) لأن شقة {student.apartment_number} لديها مندوب نشط حالياً!', 'error')
                            return redirect(url_for('manage_mandoobs'))

        user.is_active = not user.is_active
        db.session.commit()
        
        status_text = "تفعيل" if user.is_active else "تعطيل"
        flash(f'تم {status_text} حساب {user.name} بنجاح.', 'success')
        return redirect(url_for('manage_mandoobs'))

    # -----------------------------------------
    # لوحة المندوب (واجهة الجوال)
    # -----------------------------------------
    @app.route('/mandoob')
    @login_required
    def mandoob_dashboard():
        if current_user.role != 'mandoob': return "غير مصرح", 403
        return f"<h1>مرحباً بك يا {current_user.name} في صفحة التحضير!</h1> <a href='/logout'>خروج</a>"