from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed
from wtforms import StringField, DateField, TextAreaField, SubmitField, PasswordField, SelectField
from wtforms.validators import DataRequired, Length, Email, Optional
from datetime import date
# temp imports
from wtforms import StringField, SubmitField, DateField
from wtforms.validators import DataRequired

class StudentRegistrationForm(FlaskForm):
    name = StringField('Student Name', validators=[DataRequired(), Length(min=2, max=100)])
    roll_number = StringField('Admission Number', validators=[DataRequired(), Length(min=1, max=20)])
    class_name = StringField('Class', validators=[DataRequired(), Length(min=1, max=50)])
    section = StringField('Section', validators=[DataRequired(), Length(min=1, max=10)])
    date_of_birth = DateField('Date of Birth', validators=[DataRequired()])
    contact_info = StringField('Contact Number', validators=[DataRequired(), Length(min=10, max=15)])
    email = StringField('Email', validators=[Optional(), Email()])
    blood_group = StringField('Blood Group', validators=[Optional(), Length(max=10)])
    address = TextAreaField('Address', validators=[Optional()])
    father_name = StringField('Father\'s Name', validators=[DataRequired(), Length(min=2, max=100)])
    mother_name = StringField('Mother\'s Name', validators=[DataRequired(), Length(min=2, max=100)])
    session_year = StringField('Session Year', validators=[DataRequired(), Length(min=7, max=10)], default='2025-2026')
    photo = FileField('Student Photo', validators=[
        FileAllowed(['jpg', 'jpeg', 'png'], 'Images only!')
    ])
    father_photo = FileField('Father\'s Photo (Optional)', validators=[
        Optional(), FileAllowed(['jpg', 'jpeg', 'png'], 'Images only!')
    ])
    mother_photo = FileField('Mother\'s Photo (Optional)', validators=[
        Optional(), FileAllowed(['jpg', 'jpeg', 'png'], 'Images only!')
    ])
    submit = SubmitField('Generate ID Card')

class AdminLoginForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired(), Length(min=2, max=80)])
    password = PasswordField('Password', validators=[DataRequired()])
    submit = SubmitField('Login')

class BulkUploadForm(FlaskForm):
    excel_file = FileField('Excel/CSV File', validators=[
        FileAllowed(['xlsx', 'xls', 'csv'], 'Excel/CSV files only!')
    ])
    photos_zip = FileField('Photos ZIP (optional)', validators=[
        FileAllowed(['zip'], 'ZIP files only!')
    ])
    submit = SubmitField('Upload and Generate')

class TemplateUploadForm(FlaskForm):
    name = StringField('Template Name', validators=[DataRequired()])
    template_file = FileField('Template Image', validators=[
        FileAllowed(['jpg', 'jpeg', 'png'], 'Images only!')
    ])
    template_type = SelectField('Template Type',
                                choices=[('student', 'Student ID Card'), ('parent', 'Parent ID Card')],
                                default='student')
    is_default = SelectField('Set as Default', choices=[('0', 'No'), ('1', 'Yes')], default='0')
    submit = SubmitField('Upload Template')

# (Add this new form class to forms.py)
class FacultyRegistrationForm(FlaskForm):
    name = StringField('Name', validators=[DataRequired(), Length(min=2, max=100)])
    date_of_birth = DateField('Date of Birth (DOB)', validators=[Optional()])
    father_name = StringField("Father's Name", validators=[Optional(), Length(max=100)])
    designation = StringField('Designation', validators=[DataRequired(), Length(min=2, max=100)])
    employee_id = StringField('Employee ID', validators=[DataRequired(), Length(min=1, max=20)])
    employment_type = StringField('Employment Type', validators=[Optional(), Length(max=50)])
    blood_group = StringField('Blood Group', validators=[Optional(), Length(max=10)])
    contact_info = StringField('Contact Number', validators=[DataRequired(), Length(min=10, max=15)])
    address = TextAreaField('Address', validators=[Optional()])
    valid_upto = StringField('Valid Upto (MM/YY)', validators=[Optional(), Length(max=5)], description="e.g., 03/26")
    photo = FileField('Faculty Photo', validators=[
        FileAllowed(['jpg', 'jpeg', 'png'], 'Images only!')
    ])
    submit = SubmitField('Generate ID Card')

# (Update the TemplateUploadForm in forms.py)
class TemplateUploadForm(FlaskForm):
    name = StringField('Template Name', validators=[DataRequired()])
    template_file = FileField('Template Image', validators=[
        FileAllowed(['jpg', 'jpeg', 'png'], 'Images only!')
    ])
    template_type = SelectField('Template Type',
                                choices=[('student', 'Student ID Card'),
                                         ('parent', 'Parent ID Card'),
                                         ('faculty', 'Faculty ID Card')], # Add this choice
                                default='student')
    is_default = SelectField('Set as Default', choices=[('0', 'No'), ('1', 'Yes')], default='0')
    submit = SubmitField('Upload Template')

# Temp Class

class FacultyLookupForm(FlaskForm):
    """Form for faculty to look up their profile."""
    employee_id = StringField('Employee ID', validators=[DataRequired()])
    date_of_birth = DateField('Date of Birth', format='%Y-%m-%d', validators=[DataRequired()])
    submit = SubmitField('View My Profile')

# edit faculty form


# ... (your other imports and forms) ...

# ADD THIS NEW FORM CLASS FOR EDITING
class FacultyEditForm(FlaskForm):
    """A form for editing an existing faculty member's details."""
    name = StringField('Full Name', validators=[DataRequired()])
    date_of_birth = DateField('Date of Birth', format='%Y-%m-%d', validators=[DataRequired()])
    father_name = StringField("Father's Name", validators=[DataRequired()])
    designation = StringField('Designation', validators=[DataRequired()])
    employee_id = StringField('Employee ID', validators=[DataRequired()])
    employment_type = SelectField('Employment Type', choices=[('Permanent', 'Permanent'), ('Contractual', 'Contractual'), ('Guest', 'Guest')], validators=[DataRequired()])
    blood_group = StringField('Blood Group')
    contact_info = StringField('Contact Number', validators=[DataRequired(), Length(min=10, max=10)])
    address = TextAreaField('Address', validators=[DataRequired()])
    valid_upto = StringField('Valid Upto')
    photo = FileField('Update Photo')
    submit = SubmitField('Update Details')

