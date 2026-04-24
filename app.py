from flask import Flask, render_template, request, redirect, url_for, flash, send_file, jsonify, abort
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.utils import secure_filename
import os
from datetime import datetime, date
import zipfile
import io
from PIL import Image, UnidentifiedImageError
from models import db, User, Student, Faculty, IDCardTemplate, TemplateField
from forms import StudentRegistrationForm, AdminLoginForm, BulkUploadForm, TemplateUploadForm, FacultyRegistrationForm
from utils import (
    generate_qr_code,
    resize_and_crop_image,
    create_id_card_for_template,
    create_bulk_pdf,
    process_excel_upload,
)
from config import Config
from forms import FacultyRegistrationForm, FacultyEditForm
from forms import FacultyLookupForm
from flask_wtf.csrf import CSRFProtect

app = Flask(__name__)
app.config.from_object(Config())
csrf = CSRFProtect(app)

db.init_app(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'admin_login'

@login_manager.user_loader
def load_user(user_id):
    try:
        return User.query.get(int(user_id))
    except Exception:
        return None

@app.route('/admin/templates', methods=['GET', 'POST'])
@login_required
def manage_templates():
    form = TemplateUploadForm()
    if form.validate_on_submit():
        if form.template_file.data:
            filename = secure_filename(form.template_file.data.filename)
            tmpl_dir = os.path.join(app.config['UPLOAD_FOLDER'], 'templates')
            os.makedirs(tmpl_dir, exist_ok=True)
            filepath = os.path.join(tmpl_dir, filename)
            form.template_file.data.save(filepath)
            relative_path = os.path.join('templates', filename)

            template = IDCardTemplate(
                name=form.name.data,
                template_path=relative_path,
                is_default=bool(int(form.is_default.data)),
                template_type=form.template_type.data
            )

            if form.is_default.data == '1':
                IDCardTemplate.query.filter_by(is_default=True, template_type=form.template_type.data).update({'is_default': False})

            db.session.add(template)
            db.session.commit()
            flash('Template uploaded successfully!', 'success')
            return redirect(url_for('template_designer', template_id=template.id))

    templates = IDCardTemplate.query.all()
    return render_template('admin/templates.html', form=form, templates=templates)

@app.route('/')
@csrf.exempt
def index():
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    form = StudentRegistrationForm()
    if form.validate_on_submit():
        existing_student = Student.query.filter_by(roll_number=form.roll_number.data).first()
        if existing_student:
            flash('Roll number already exists!', 'error')
            return render_template('register.html', form=form)

        photo_path, father_photo_path, mother_photo_path = None, None, None
        photo_dir = os.path.join(app.config['UPLOAD_FOLDER'], 'photos')
        os.makedirs(photo_dir, exist_ok=True)

        if form.photo.data:
            filename = secure_filename(f"{form.roll_number.data}_student_{form.photo.data.filename}")
            path = os.path.join(photo_dir, filename)
            form.photo.data.save(path)
            photo_path = resize_and_crop_image(path, size=(200, 250))

        if form.father_photo.data:
            filename = secure_filename(f"{form.roll_number.data}_father_{form.father_photo.data.filename}")
            path = os.path.join(photo_dir, filename)
            form.father_photo.data.save(path)
            father_photo_path = resize_and_crop_image(path, size=(200, 250))

        if form.mother_photo.data:
            filename = secure_filename(f"{form.roll_number.data}_mother_{form.mother_photo.data.filename}")
            path = os.path.join(photo_dir, filename)
            form.mother_photo.data.save(path)
            mother_photo_path = resize_and_crop_image(path, size=(200, 250))

        student = Student(
            name=form.name.data, roll_number=form.roll_number.data, class_name=form.class_name.data,
            section=form.section.data, date_of_birth=form.date_of_birth.data, contact_info=form.contact_info.data,
            email=form.email.data, blood_group=form.blood_group.data, address=form.address.data,
            father_name=form.father_name.data, mother_name=form.mother_name.data,
            session_year=form.session_year.data, photo_path=photo_path,
            father_photo_path=father_photo_path, mother_photo_path=mother_photo_path
        )
        db.session.add(student)
        db.session.commit()

        student_url = url_for('student_profile', student_id=student.id, _external=True)
        student.qr_code_path = generate_qr_code(student_url, f"{student.roll_number}")
        db.session.commit()

        flash('Student registered successfully! You can now download ID cards from their profile.', 'success')
        return redirect(url_for('student_profile', student_id=student.id))

    return render_template('register.html', form=form)

@app.route('/add_faculty', methods=['GET', 'POST'])
def add_faculty():
    form = FacultyRegistrationForm()
    if form.validate_on_submit():
        existing_faculty = Faculty.query.filter_by(employee_id=form.employee_id.data).first()
        if existing_faculty:
            flash('Employee ID already exists!', 'error')
            return render_template('add_faculty.html', form=form)

        photo_path = None
        if form.photo.data:
            photo_dir = os.path.join(app.config['UPLOAD_FOLDER'], 'photos')
            os.makedirs(photo_dir, exist_ok=True)
            filename = secure_filename(f"faculty_{form.employee_id.data}_{form.photo.data.filename}")
            path = os.path.join(photo_dir, filename)
            form.photo.data.save(path)
            photo_path = resize_and_crop_image(path, size=(200, 250))

        faculty_member = Faculty(
            name=form.name.data, date_of_birth=form.date_of_birth.data,
            father_name=form.father_name.data, designation=form.designation.data,
            employee_id=form.employee_id.data, employment_type=form.employment_type.data,
            blood_group=form.blood_group.data, contact_info=form.contact_info.data,
            address=form.address.data, valid_upto=form.valid_upto.data,
            photo_path=photo_path
        )
        db.session.add(faculty_member)
        db.session.commit()

        qr_data = f"Name: {faculty_member.name}\nID: {faculty_member.employee_id}\nDesignation: {faculty_member.designation}"
        faculty_member.qr_code_path = generate_qr_code(qr_data, f"faculty_{faculty_member.employee_id}")
        db.session.commit()

        flash('Faculty registration successful! The ID card will be processed by the administration.', 'success')
        return redirect(url_for('index'))
    return render_template('add_faculty.html', form=form)

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    form = AdminLoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        if user and user.check_password(form.password.data):
            login_user(user)
            return redirect(url_for('admin_dashboard'))
        flash('Invalid username or password', 'error')
    return render_template('admin/login.html', form=form)

@app.route('/admin/logout')
@login_required
def admin_logout():
    logout_user()
    return redirect(url_for('admin_login'))

@app.route('/admin/dashboard')
@login_required
@csrf.exempt
def admin_dashboard():
    total_students = Student.query.count()
    total_faculty = Faculty.query.count()
    templates_count = IDCardTemplate.query.count()
    return render_template(
        'admin/dashboard.html', total_students=total_students, total_faculty=total_faculty, templates_count=templates_count
    )

@app.route('/admin/manage')
@login_required
@csrf.exempt
def admin_manage():
    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '')

    class_filter = request.args.get('class_filter', '')
    section_filter = request.args.get('section_filter', '')
    
    sort_by = request.args.get('sort_by', 'class_name') 
    sort_order = request.args.get('sort_order', 'asc')

    per_page = request.args.get('per_page', 40, type=int)
    if per_page < 1:
        per_page = 40

    query = Student.query

    if search:
        query = query.filter(
            Student.name.contains(search) | Student.roll_number.contains(search)
        )

    if class_filter:
        query = query.filter(Student.class_name == class_filter)
    if section_filter:
        query = query.filter(Student.section == section_filter)

    if sort_by == 'class_name':
        if sort_order == 'desc':
            query = query.order_by(Student.class_name.desc(), Student.section.desc(), Student.name.desc())
        else:
            query = query.order_by(Student.class_name.asc(), Student.section.asc(), Student.name.asc())
    elif sort_by == 'roll_number':
        if sort_order == 'desc':
            query = query.order_by(Student.roll_number.desc())
        else:
            query = query.order_by(Student.roll_number.asc())
    elif sort_by == 'name':
        if sort_order == 'desc':
            query = query.order_by(Student.name.desc())
        else:
            query = query.order_by(Student.name.asc())

    students = query.paginate(page=page, per_page=per_page, error_out=False)

    available_classes = [c[0] for c in db.session.query(Student.class_name).distinct().order_by(Student.class_name).all()]
    available_sections = [s[0] for s in db.session.query(Student.section).distinct().order_by(Student.section).all()]

    return render_template(
        'admin/manage.html',
        students=students,
        search=search,
        class_filter=class_filter,
        section_filter=section_filter,
        sort_by=sort_by,
        sort_order=sort_order,
        available_classes=available_classes,
        available_sections=available_sections,
        per_page=per_page
    )

@app.route('/admin/manage_faculty')
@login_required
@csrf.exempt
def manage_faculty():
    page = request.args.get('page', 1, type=int)

    designation_filter = request.args.get('designation_filter', '')
    sort_by = request.args.get('sort_by', 'name')
    sort_order = request.args.get('sort_order', 'asc')

    query = Faculty.query

    if designation_filter:
        query = query.filter(Faculty.designation == designation_filter)

    if sort_by in ['name', 'employee_id', 'designation']:
        if sort_order == 'desc':
            query = query.order_by(getattr(Faculty, sort_by).desc())
        else:
            query = query.order_by(getattr(Faculty, sort_by).asc())

    faculty_list = query.paginate(page=page, per_page=20, error_out=False)

    available_designations = [d[0] for d in db.session.query(Faculty.designation).distinct().order_by(Faculty.designation).all()]

    return render_template(
        'admin/manage_faculty.html',
        faculty_list=faculty_list,
        designation_filter=designation_filter,
        sort_by=sort_by,
        sort_order=sort_order,
        available_designations=available_designations
    )

@app.route('/admin/bulk_upload', methods=['GET', 'POST'])
@login_required
def bulk_upload():
    form = BulkUploadForm()
    if form.validate_on_submit():
        photo_map = {}
        if form.photos_zip.data:
            photo_dir = os.path.join(app.config['UPLOAD_FOLDER'], 'photos')
            os.makedirs(photo_dir, exist_ok=True)
            try:
                with zipfile.ZipFile(io.BytesIO(form.photos_zip.data.read())) as z:
                    for filename in z.namelist():
                        if filename.startswith('__MACOSX/') or '._' in filename or '.DS_Store' in filename: continue
                        basename = os.path.basename(filename)
                        if not basename: continue

                        parts = basename.split('_')
                        roll_number = parts[0]
                        if roll_number not in photo_map: photo_map[roll_number] = {}

                        target_filename = secure_filename(f"{roll_number}_{basename}")
                        photo_path = os.path.join(photo_dir, target_filename)

                        with open(photo_path, 'wb') as f: f.write(z.read(filename))

                        try:
                            processed_path = resize_and_crop_image(photo_path, size=(200, 250))
                            type_identifier = parts[1][0].lower() if len(parts) >= 2 else None
                            if type_identifier == 'f': photo_map[roll_number]['father'] = processed_path
                            elif type_identifier == 'm': photo_map[roll_number]['mother'] = processed_path
                            elif type_identifier == 's': photo_map[roll_number]['student'] = processed_path
                            else:
                                if 'student' not in photo_map[roll_number]:
                                    photo_map[roll_number]['student'] = processed_path
                                else:
                                    app.logger.warning(f"Could not identify photo type for '{basename}'.")
                        except UnidentifiedImageError:
                            app.logger.warning(f"Skipping unidentified image file from zip: {filename}")
            except zipfile.BadZipFile:
                flash('The uploaded photos ZIP file is corrupted.', 'error')
                return render_template('admin/bulk_upload.html', form=form)

        if form.excel_file.data:
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], 'generated', secure_filename(form.excel_file.data.filename))
            form.excel_file.data.save(filepath)
            students_data = process_excel_upload(filepath)
            success_count = 0

            for data in students_data:
                if not data.get('roll_number') or Student.query.filter_by(roll_number=data['roll_number']).first(): continue

                raw_dob = data.get('date_of_birth')
                dob = None
                if raw_dob: 
                    if isinstance(raw_dob, date): 
                        dob = raw_dob
                    elif isinstance(raw_dob, datetime): 
                        dob = raw_dob.date()
                    elif isinstance(raw_dob, str): 
                        date_formats = [
                            '%Y-%m-%d', '%d/%m/%Y', '%d-%m-%Y', '%m/%d/%Y', '%m-%d-%Y',
                            '%d/%m/%y', '%d-%m-%y', '%m/%d/%y', '%m-%d-%y',
                        ]
                        for fmt in date_formats:
                            try:
                                dob = datetime.strptime(raw_dob.strip(), fmt).date()
                                break 
                            except ValueError:
                                continue 

                        if dob is None:
                            dob = date(2000, 1, 1) 
                    else:
                        dob = date(2000, 1, 1) 
                else: 
                    dob = date(2000, 1, 1) 

                raw_expiry = data.get('expiry_date')
                expiry_date = None
                if raw_expiry:
                    if isinstance(raw_expiry, date):
                        expiry_date = raw_expiry
                    elif isinstance(raw_expiry, datetime):
                        expiry_date = raw_expiry.date()
                    elif isinstance(raw_expiry, str):
                        date_formats = [
                            '%Y-%m-%d', '%d/%m/%Y', '%d-%m-%Y', '%m/%d/%Y', '%m-%d-%Y',
                            '%d/%m/%y', '%d-%m-%y', '%m/%d/%y', '%m-%d-%y'
                        ]
                        for fmt in date_formats:
                            try:
                                expiry_date = datetime.strptime(raw_expiry.strip(), fmt).date()
                                break
                            except ValueError:
                                continue

                roll_num_str = str(data.get('roll_number', ''))
                student_photos = photo_map.get(roll_num_str, {})

                student = Student(
                    name=data.get('name'), roll_number=data.get('roll_number'), class_name=data.get('class_name'),
                    section=data.get('section'), date_of_birth=dob, contact_info=data.get('contact_info'),
                    email=data.get('email'), blood_group=data.get('blood_group'), address=data.get('address'),
                    father_name=data.get('father_name'), mother_name=data.get('mother_name'),
                    session_year=data.get('session_year', '2025-2026'), expiry_date=expiry_date,
                    photo_path=student_photos.get('student'), father_photo_path=student_photos.get('father'),
                    mother_photo_path=student_photos.get('mother')
                )
                db.session.add(student)
                db.session.commit()

                student_url = url_for('student_profile', student_id=student.id, _external=True)
                student.qr_code_path = generate_qr_code(student_url, f"{student.roll_number}")
                db.session.commit()
                success_count += 1

            flash(f'Successfully processed {success_count} students!', 'success')
            return redirect(url_for('admin_manage'))

    return render_template('admin/bulk_upload.html', form=form)

@app.route('/admin/student/<int:student_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_student(student_id):
    student = Student.query.get_or_404(student_id)
    form = StudentRegistrationForm(obj=student)
    if form.validate_on_submit():
        old_photo, old_father_photo, old_mother_photo = student.photo_path, student.father_photo_path, student.mother_photo_path
        form.populate_obj(student)
        photo_dir = os.path.join(app.config['UPLOAD_FOLDER'], 'photos')

        if form.photo.data:
            filename = secure_filename(f"{student.roll_number}_student_{form.photo.data.filename}")
            path = os.path.join(photo_dir, filename)
            form.photo.data.save(path)
            student.photo_path = resize_and_crop_image(path, size=(200, 250))
        else: student.photo_path = old_photo
        if form.father_photo.data:
            filename = secure_filename(f"{student.roll_number}_father_{form.father_photo.data.filename}")
            path = os.path.join(photo_dir, filename)
            form.father_photo.data.save(path)
            student.father_photo_path = resize_and_crop_image(path, size=(200, 250))
        else: student.father_photo_path = old_father_photo
        if form.mother_photo.data:
            filename = secure_filename(f"{student.roll_number}_mother_{form.mother_photo.data.filename}")
            path = os.path.join(photo_dir, filename)
            form.mother_photo.data.save(path)
            student.mother_photo_path = resize_and_crop_image(path, size=(200, 250))
        else: student.mother_photo_path = old_mother_photo

        db.session.commit()
        flash('Student details updated successfully!', 'success')
        return redirect(url_for('admin_manage'))

    return render_template('admin/edit_student.html', form=form, student=student)

@app.route('/admin/student/<int:student_id>/delete', methods=['POST'])
@login_required
def delete_student(student_id):
    student = Student.query.get_or_404(student_id)
    db.session.delete(student)
    db.session.commit()
    flash(f'Student "{student.name}" has been deleted.', 'success')
    return redirect(url_for('admin_manage'))

@app.route('/admin/bulk_delete_students', methods=['POST'])
@login_required
def bulk_delete_students():
    student_ids = request.form.getlist('student_ids')

    if not student_ids:
        flash('No students selected for deletion.', 'warning')
        return redirect(url_for('admin_manage'))

    students_to_delete = Student.query.filter(Student.id.in_(student_ids)).all()

    deleted_count = 0
    for student in students_to_delete:
        paths_to_delete = [
            student.photo_path,
            student.father_photo_path,
            student.mother_photo_path,
            student.qr_code_path
        ]
        for path in paths_to_delete:
            if path:
                full_path = os.path.join(app.config['UPLOAD_FOLDER'], path)
                if os.path.exists(full_path):
                    try:
                        os.remove(full_path)
                    except OSError as e:
                        app.logger.error(f"Error deleting file {full_path}: {e}")

        db.session.delete(student)
        deleted_count += 1

    if deleted_count > 0:
        db.session.commit()
        flash(f'Successfully deleted {deleted_count} students.', 'success')

    return redirect(url_for('admin_manage'))

@app.route('/student/<int:student_id>')
@csrf.exempt
def student_profile(student_id):
    student = Student.query.get_or_404(student_id)
    can_gen_student_id = bool(IDCardTemplate.query.filter_by(is_default=True, template_type='student').first())
    can_gen_parent_id = bool(IDCardTemplate.query.filter_by(is_default=True, template_type='parent').first())
    return render_template('student_profile.html', student=student, can_gen_student_id=can_gen_student_id, can_gen_parent_id=can_gen_parent_id)

@app.route('/admin/student/<int:student_id>/download')
@login_required
@csrf.exempt
def download_student_id(student_id):
    student = Student.query.get_or_404(student_id)
    template = IDCardTemplate.query.filter_by(is_default=True, template_type='student').first()
    if not template:
        flash('No default student template found!', 'error')
        return redirect(url_for('student_profile', student_id=student.id))

    template_path = os.path.join(app.config['UPLOAD_FOLDER'], template.template_path)
    if not os.path.exists(template_path):
        flash('Template image file not found!', 'error')
        return redirect(url_for('student_profile', student_id=student.id))
    try:
        base_template_img = Image.open(template_path).convert('RGBA')
    except Exception as e:
        flash(f'Error loading template image: {e}', 'error')
        return redirect(url_for('student_profile', student_id=student.id))

    buffer = io.BytesIO()
    create_id_card_for_template(student, template, base_template_img, buffer)
    buffer.seek(0)
    return send_file(buffer, mimetype='image/png', as_attachment=True, download_name=f"{student.roll_number}_id.png")

@app.route('/admin/student/<int:student_id>/download_parent_id')
@login_required
@csrf.exempt
def download_parent_id(student_id):
    student = Student.query.get_or_404(student_id)
    template = IDCardTemplate.query.filter_by(is_default=True, template_type='parent').first()
    if not template:
        flash('No default parent template found!', 'error')
        return redirect(url_for('student_profile', student_id=student.id))
    
    template_path = os.path.join(app.config['UPLOAD_FOLDER'], template.template_path)
    if not os.path.exists(template_path):
        flash('Template image file not found!', 'error')
        return redirect(url_for('student_profile', student_id=student.id))
    try:
        base_template_img = Image.open(template_path).convert('RGBA')
    except Exception as e:
        flash(f'Error loading template image: {e}', 'error')
        return redirect(url_for('student_profile', student_id=student.id))

    buffer = io.BytesIO()
    create_id_card_for_template(student, template, base_template_img, buffer)
    buffer.seek(0)
    return send_file(buffer, mimetype='image/png', as_attachment=True, download_name=f"{student.roll_number}_parent_id.png")

@app.route('/admin/faculty/<int:faculty_id>/download')
@login_required
@csrf.exempt
def download_faculty_id(faculty_id):
    faculty_member = Faculty.query.get_or_404(faculty_id)
    template = IDCardTemplate.query.filter_by(is_default=True, template_type='faculty').first()
    if not template:
        flash('No default faculty template found!', 'error')
        return redirect(url_for('manage_faculty'))
    
    template_path = os.path.join(app.config['UPLOAD_FOLDER'], template.template_path)
    if not os.path.exists(template_path):
        flash('Template image file not found!', 'error')
        return redirect(url_for('manage_faculty'))
    try:
        base_template_img = Image.open(template_path).convert('RGBA')
    except Exception as e:
        flash(f'Error loading template image: {e}', 'error')
        return redirect(url_for('manage_faculty'))

    buffer = io.BytesIO()
    create_id_card_for_template(faculty_member, template, base_template_img, buffer)
    buffer.seek(0)
    return send_file(buffer, mimetype='image/png', as_attachment=True, download_name=f"faculty_{faculty_member.employee_id}_id.png")

# --- SYNCHRONOUS BULK GENERATION ---
@app.route('/admin/download_bulk', methods=['POST'])
@login_required
def download_bulk():
    item_ids = request.form.getlist('student_ids')
    if not item_ids:
        flash('No items selected!', 'warning')
        return redirect(request.referrer or url_for('admin_manage'))

    card_type = request.form.get('card_type', 'student')
    layout = request.form.get('layout', '10_per_sheet')

    # Find the correct template model
    template_type = 'faculty' if card_type == 'faculty' else 'parent' if card_type == 'parent' else 'student'
    template_model = IDCardTemplate.query.filter_by(is_default=True, template_type=template_type).first()
    
    if not template_model:
        flash(f"No default template found for type '{template_type}'.", 'error')
        return redirect(request.referrer or url_for('admin_manage'))

    # Load the base template image
    template_path = os.path.join(app.config['UPLOAD_FOLDER'], template_model.template_path)
    if not os.path.exists(template_path):
        flash(f"Template file not found at {template_path}", 'error')
        return redirect(request.referrer or url_for('admin_manage'))
        
    try:
        base_template_img = Image.open(template_path).convert('RGBA')
    except Exception as e:
        flash(f"Error loading template image: {e}", 'error')
        return redirect(request.referrer or url_for('admin_manage'))

    # Fetch the people to process
    if card_type == 'faculty':
        people = Faculty.query.filter(Faculty.id.in_(item_ids)).all()
    else: 
        people = Student.query.filter(Student.id.in_(item_ids)).all()
    
    if not people:
        flash('No valid records found for the selected IDs.', 'error')
        return redirect(request.referrer or url_for('admin_manage'))

    try:
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        file_name = f'bulk_{card_type}s_{timestamp}.pdf'
        
        # Generates PDF immediately in memory (avoiding disk I/O errors)
        pdf_buffer = io.BytesIO()
        create_bulk_pdf(people, template_model, base_template_img, pdf_buffer, layout, card_type)
        pdf_buffer.seek(0)
        
        # Returns file directly to browser from memory
        return send_file(pdf_buffer, mimetype='application/pdf', as_attachment=True, download_name=file_name)
        
    except Exception as e:
        app.logger.error(f"Error generating bulk PDF: {e}")
        flash('An error occurred while generating the bulk PDF. Please try again.', 'error')
        return redirect(request.referrer or url_for('admin_manage'))


@app.route('/admin/template_designer/<int:template_id>')
@login_required
@csrf.exempt
def template_designer(template_id):
    template = IDCardTemplate.query.get_or_404(template_id)
    return render_template('admin/template_designer.html', template=template)

@app.route('/admin/save_field_position', methods=['POST'])
@login_required
@csrf.exempt
def save_field_position():
    data = request.get_json() or {}
    field = TemplateField.query.get(data.get('field_id'))
    if field:
        field.x_position = int(data.get('x', field.x_position))
        field.y_position = int(data.get('y', field.y_position))
        field.is_active = bool(data.get('is_active', field.is_active))
        field.is_static = bool(data.get('is_static', field.is_static))
        if 'font_size' in data:
            field.font_size = int(data.get('font_size', field.font_size))
            field.font_color = data.get('font_color', field.font_color)
            field.font_family = data.get('font_family', field.font_family)
            field.is_bold = bool(data.get('is_bold', field.is_bold))
            field.is_italic = bool(data.get('is_italic', field.is_italic))
            field.text_alignment = data.get('text_alignment', field.text_alignment)
            field.rotation = int(data.get('rotation', field.rotation))
        if 'width' in data:
            field.width = int(data.get('width', field.width))
            field.height = int(data.get('height', field.height))
        db.session.commit()
        return jsonify({'success': True})
    return jsonify({'success': False, 'error': 'Field not found'})

@app.route('/admin/reset_template', methods=['POST'])
@login_required
@csrf.exempt
def reset_template():
    data = request.get_json() or {}
    template_id = data.get('template_id')
    if template_id:
        TemplateField.query.filter_by(template_id=template_id).delete()
        db.session.commit()
        return jsonify({'success': True})
    return jsonify({'success': False, 'error': 'Template not found'})

@app.route('/admin/create_field', methods=['POST'])
@login_required
@csrf.exempt
def create_field():
    data = request.get_json() or {}
    field = TemplateField(**data)
    db.session.add(field)
    db.session.commit()
    return jsonify({'success': True, 'field_id': field.id, 'field_name': field.field_name, 'field_label': field.field_label, 'x': field.x_position, 'y': field.y_position, 'width': field.width, 'height': field.height})

@app.route('/admin/get_field/<int:field_id>')
@login_required
@csrf.exempt
def get_field(field_id):
    field = TemplateField.query.get_or_404(field_id)
    return jsonify({'success': True,'field': {
            'id': field.id, 'field_name': field.field_name, 'field_label': field.field_label,
            'x_position': field.x_position, 'y_position': field.y_position, 'font_size': field.font_size,
            'font_color': field.font_color, 'font_family': field.font_family, 'is_bold': field.is_bold,
            'is_italic': field.is_italic, 'text_alignment': field.text_alignment, 'rotation': field.rotation,
            'is_active': field.is_active, 'is_static': field.is_static, 'width': field.width, 'height': field.height
        }})

@app.route('/admin/delete_field/<int:field_id>', methods=['DELETE'])
@login_required
def delete_field(field_id):
    field = TemplateField.query.get_or_404(field_id)
    db.session.delete(field)
    db.session.commit()
    return jsonify({'success': True})

@app.route('/admin/preview_template/<int:template_id>')
@login_required
@csrf.exempt
def preview_template(template_id):
    template = IDCardTemplate.query.get_or_404(template_id)
    sample_person = None

    if template.template_type == 'faculty':
        sample_person = Faculty(
            name='DR. ARYA STARK', employee_id='EMP98765', designation='PGT (Physics)',
            date_of_birth=date(1985, 5, 15), father_name='Eddard Stark',
            employment_type='Permanent', blood_group='A-',
            contact_info='9876543210', address='Winterfell, North',
            valid_upto='03/28'
        )
    else:
        sample_person = Student(
            name='JOHN SNOW', roll_number='12345', class_name='10', section='A',
            date_of_birth=date(2008, 1, 1), contact_info='1234567890', email='john@example.com',
            blood_group='O+', address='123 Castle Black, The Wall', father_name='Rhaegar Targaryen',
            mother_name='Lyanna Stark', session_year='2025-2026'
        )

    placeholder_dir = os.path.join(app.config['STATIC_FOLDER'], 'img')
    sample_person.photo_path = os.path.join(placeholder_dir, 'placeholder_photo.png')
    sample_person.qr_code_path = os.path.join(placeholder_dir, 'placeholder_qr.png')
    if isinstance(sample_person, Student):
        sample_person.father_photo_path = os.path.join(placeholder_dir, 'placeholder_photo.png')
        sample_person.mother_photo_path = os.path.join(placeholder_dir, 'placeholder_photo.png')

    buffer = io.BytesIO()
    create_id_card_for_template(sample_person, template, buffer)
    buffer.seek(0)
    return send_file(buffer, mimetype='image/png')

@app.route('/uploads/<path:filename>')
def uploaded_file(filename):
    return send_file(os.path.join(app.config['UPLOAD_FOLDER'], filename))

@app.route('/admin/faculty/<int:faculty_id>/view')
@login_required
def view_faculty_id(faculty_id):
    faculty_member = Faculty.query.get_or_404(faculty_id)
    template = IDCardTemplate.query.filter_by(is_default=True, template_type='faculty').first()

    if not template:
        flash('No default faculty template found!', 'error')
        return redirect(url_for('manage_faculty'))

    buffer = io.BytesIO()
    create_id_card_for_template(faculty_member, template, buffer)
    buffer.seek(0)

    return send_file(buffer, mimetype='image/png')

@app.route('/admin/faculty/<int:faculty_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_faculty(faculty_id):
    faculty_member = Faculty.query.get_or_404(faculty_id)
    form = FacultyEditForm(obj=faculty_member)

    if form.validate_on_submit():
        old_photo_path = faculty_member.photo_path

        form.populate_obj(faculty_member)

        if form.photo.data:
            photo_dir = os.path.join(app.config['UPLOAD_FOLDER'], 'photos')
            filename = secure_filename(f"faculty_{faculty_member.employee_id}_{form.photo.data.filename}")

            full_path = os.path.join(photo_dir, filename)
            form.photo.data.save(full_path)
            resize_and_crop_image(full_path, size=(200, 250))

            faculty_member.photo_path = os.path.join('photos', filename)
        else:
            faculty_member.photo_path = old_photo_path

        db.session.commit()
        flash(f'Details for {faculty_member.name} updated successfully!', 'success')
        return redirect(url_for('manage_faculty'))

    return render_template('admin/edit_faculty.html', form=form, faculty=faculty_member)

@app.route('/admin/faculty/<int:faculty_id>/delete', methods=['POST'])
@login_required
def delete_faculty(faculty_id):
    faculty_member = Faculty.query.get_or_404(faculty_id)

    paths_to_delete = [faculty_member.photo_path, faculty_member.qr_code_path]
    for path in paths_to_delete:
        if path:
            full_path = os.path.join(app.config['UPLOAD_FOLDER'], path)
            if os.path.exists(full_path):
                try:
                    os.remove(full_path)
                except OSError as e:
                    app.logger.error(f"Error deleting file {full_path}: {e}")

    db.session.delete(faculty_member)
    db.session.commit()
    flash(f'Faculty member {faculty_member.name} has been deleted.', 'success')
    return redirect(url_for('manage_faculty'))


@app.route('/admin/template/delete/<int:template_id>', methods=['POST'])
@login_required
def delete_template(template_id):
    template = IDCardTemplate.query.get_or_404(template_id)

    if template.template_path:
        full_path = os.path.join(app.config['UPLOAD_FOLDER'], template.template_path)
        try:
            if os.path.exists(full_path):
                os.remove(full_path)
        except OSError as e:
            app.logger.error(f"Error deleting template file {full_path}: {e}")

    db.session.delete(template)
    db.session.commit()

    flash(f'Template "{template.name}" has been deleted successfully.', 'success')
    return redirect(url_for('manage_templates'))

@app.route('/faculty/lookup', methods=['GET', 'POST'])
def faculty_lookup():
    form = FacultyLookupForm()
    if form.validate_on_submit():
        employee_id = form.employee_id.data
        dob = form.date_of_birth.data

        faculty_member = Faculty.query.filter_by(
            employee_id=employee_id,
            date_of_birth=dob
        ).first()

        if faculty_member:
            return render_template('faculty_profile.html', faculty=faculty_member)
        else:
            flash('No matching record found. Please check your Employee ID and Date of Birth.', 'danger')
            return redirect(url_for('faculty_lookup'))

    return render_template('faculty_lookup.html', form=form)

@app.cli.command("init-db")
def init_db_command():
    db.create_all()
    if User.query.filter_by(username='nielitadmin').first() is None:
        admin = User(
            username='nielitadmin',
            email='admin@nielit.gov.in',
            role='admin'
        )
        admin.set_password('admin123')
        db.session.add(admin)
        db.session.commit()
        print("Database initialized and admin user created.")
    else:
        print("Admin user already exists.")

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001, debug=True)