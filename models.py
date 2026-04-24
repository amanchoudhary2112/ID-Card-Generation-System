from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import os

db = SQLAlchemy()

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(120), nullable=False)
    role = db.Column(db.String(20), default='admin')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    __table_args__ = {'extend_existing': True}

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class IDCardTemplate(db.Model):
    __tablename__ = 'id_card_template'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    template_path = db.Column(db.String(200), nullable=False)
    is_default = db.Column(db.Boolean, default=False)
    template_type = db.Column(db.String(20), nullable=False, default='student')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    fields = db.relationship('TemplateField', backref='template', cascade="all, delete-orphan")
    
    __table_args__ = {'extend_existing': True}

    def __repr__(self):
        return f'<IDCardTemplate {self.name}>'

class TemplateField(db.Model):
    __tablename__ = 'template_field'
    id = db.Column(db.Integer, primary_key=True)
    template_id = db.Column(db.Integer, db.ForeignKey('id_card_template.id'), nullable=False)
    field_name = db.Column(db.String(50), nullable=False)
    x_position = db.Column(db.Integer, default=0)
    y_position = db.Column(db.Integer, default=0)
    font_size = db.Column(db.Integer, default=16)
    font_color = db.Column(db.String(7), default='#000000')
    field_label = db.Column(db.String(100), nullable=False)
    is_active = db.Column(db.Boolean, default=True)
    is_static = db.Column(db.Boolean, default=False)
    font_family = db.Column(db.String(50), default='arial.ttf')
    is_bold = db.Column(db.Boolean, default=False)
    is_italic = db.Column(db.Boolean, default=False)
    text_alignment = db.Column(db.String(10), default='left')
    rotation = db.Column(db.Integer, default=0)
    width = db.Column(db.Integer, nullable=True)
    height = db.Column(db.Integer, nullable=True)

    __table_args__ = {'extend_existing': True}

class Student(db.Model):
    __tablename__ = 'students'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    roll_number = db.Column(db.String(20), unique=True, nullable=False)
    class_name = db.Column(db.String(50), nullable=False)
    section = db.Column(db.String(10), nullable=False)
    date_of_birth = db.Column(db.Date, nullable=False)
    contact_info = db.Column(db.String(20), nullable=False)
    email = db.Column(db.String(120))
    blood_group = db.Column(db.String(10))
    address = db.Column(db.Text)
    father_name = db.Column(db.String(100))
    mother_name = db.Column(db.String(100))
    session_year = db.Column(db.String(10), default='2025-2026')
    photo_path = db.Column(db.String(200))
    father_photo_path = db.Column(db.String(200))
    mother_photo_path = db.Column(db.String(200))
    qr_code_path = db.Column(db.String(200))
    expiry_date = db.Column(db.Date)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    __table_args__ = {'extend_existing': True}

class Faculty(db.Model):
    __tablename__ = 'faculty'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    date_of_birth = db.Column(db.Date)
    father_name = db.Column(db.String(100))
    designation = db.Column(db.String(100), nullable=False)
    employee_id = db.Column(db.String(20), unique=True, nullable=False)
    employment_type = db.Column(db.String(50))
    blood_group = db.Column(db.String(10))
    contact_info = db.Column(db.String(20), nullable=False)
    address = db.Column(db.Text)
    valid_upto = db.Column(db.String(7))
    photo_path = db.Column(db.String(200))
    qr_code_path = db.Column(db.String(200))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    __table_args__ = {'extend_existing': True}