from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime

# تهيئة كائن قاعدة البيانات بدون ربطه بالتطبيق (سيتم الربط لاحقاً)
db = SQLAlchemy()

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    is_active = db.Column(db.Boolean, default=True) # العمود الجديد للتعطيل والتفعيل

class Student(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(100), nullable=False)
    apartment_number = db.Column(db.Integer, nullable=False)
    room_number = db.Column(db.Integer, nullable=False)
    status = db.Column(db.String(20), default='فعال')
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)

class Attendance(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('student.id'), nullable=False)
    date = db.Column(db.Date, default=datetime.utcnow)
    status = db.Column(db.String(20), nullable=False)
    recorded_by = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)