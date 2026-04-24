import os
import qrcode
import io
from PIL import Image, ImageDraw, ImageFont
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.utils import ImageReader
from reportlab.lib.units import mm
from datetime import datetime, date
import pandas as pd
from config import Config
from models import Student, Faculty

# Global cache for performance optimization
_template_cache = {}
_font_cache = {}

def generate_qr_code(data, filename):
    """Generate a QR code image and save it."""
    qr = qrcode.QRCode(version=1, error_correction=qrcode.constants.ERROR_CORRECT_L, box_size=10, border=4)
    qr.add_data(data)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    img_path = os.path.join(Config.UPLOAD_FOLDER, 'generated', f'qr_{filename}.png')
    os.makedirs(os.path.dirname(img_path), exist_ok=True)
    img.save(img_path)
    return img_path

def resize_and_crop_image(image_path, size=(300, 350)):
    """Resize and crop an image to a square, then save it."""
    with Image.open(image_path) as img:
        if img.mode in ('RGBA', 'LA', 'P'):
            img = img.convert('RGB')

        width, height = img.size

        if width > height:
            left = (width - height) / 2
            top = 0
            right = (width + height) / 2
            bottom = height
        else:
            left = 0
            top = 0
            right = width
            bottom = width

        img = img.crop((left, top, right, bottom))
        img = img.resize(size, Image.Resampling.LANCZOS) # Use LANCZOS for potentially better speed/quality balance

        path_parts = os.path.splitext(image_path)
        processed_path = f"{path_parts[0]}_processed{path_parts[1]}"
        img.save(processed_path)
        if os.path.exists(image_path):
            os.remove(image_path)
        return processed_path

# --- OPTIMIZED SINGLE CARD GENERATION FUNCTION (WITH HYBRID OPTIMIZATIONS) ---
# In utils.py, replace BOTH of your old create_id_card_for_template functions with this one

def create_id_card_for_template(person, template_model, base_template_img, output_buffer):
    """
    Generates a single ID card image using a pre-loaded template image
    and saves it to an in-memory buffer.
    """
    if not template_model or not base_template_img: return None

    from models import TemplateField
    try:
        # Start with a fresh copy of the pre-loaded template
        template = base_template_img.copy()
        if template.mode == 'RGBA':
            background = Image.new('RGB', template.size, (255, 255, 255))
            background.paste(template, (0, 0), template)
            template = background
        elif template.mode != 'RGB':
             template = template.convert('RGB')

        template_width, template_height = template.size
        REFERENCE_WIDTH = 600.0
        global scale
        scale = template_width / REFERENCE_WIDTH

        # --- get_scaled_font function ---
        def get_scaled_font(size, font_family='arial.ttf', is_bold=False, is_italic=False):
            size = size or 16 # Default size if None
            scaled_size = int(size * scale)
            cache_key = (font_family, scaled_size, is_bold, is_italic)
            if cache_key in _font_cache:
                return _font_cache[cache_key]
            
            font_name_lower = font_family.lower()
            styled_font_filename = font_family
            # (Arial/Times/Inter/Roboto filename logic...)
            if 'arial' in font_name_lower:
                if is_bold and is_italic: styled_font_filename = 'Arial Bold Italic.ttf'
                elif is_bold: styled_font_filename = 'Arial Bold.ttf'
                elif is_italic: styled_font_filename = 'Arial Italic.ttf'
                else: styled_font_filename = 'Arial.ttf'
            elif 'times' in font_name_lower:
                 if is_bold and is_italic: styled_font_filename = 'Times New Roman Bold Italic.ttf'
                 elif is_bold: styled_font_filename = 'Times New Roman Bold.ttf'
                 elif is_italic: styled_font_filename = 'Times New Roman Italic.ttf'
                 else: styled_font_filename = 'Times New Roman.ttf'
            elif 'inter' in font_name_lower:
                 if is_bold: styled_font_filename = 'Inter-Bold.ttf'
                 else: styled_font_filename = 'Inter-Regular.ttf'
            elif 'roboto' in font_name_lower:
                 if is_bold: styled_font_filename = 'Roboto-Bold.ttf'
                 else: styled_font_filename = 'Roboto-Regular.ttf'

            search_paths = [ os.path.join(Config.STATIC_FOLDER, 'fonts'), '/System/Library/Fonts/Supplemental', '/Library/Fonts', 'C:\\Windows\\Fonts', '/usr/share/fonts/truetype/msttcorefonts/']
            font_path = None
            for path in search_paths:
                potential_path = os.path.join(path, styled_font_filename)
                if os.path.exists(potential_path):
                    font_path = potential_path
                    break
            
            try:
                if font_path:
                    font = ImageFont.truetype(font_path, scaled_size)
                    _font_cache[cache_key] = font
                    return font
            except IOError:
                print(f"WARNING: Could not load specific font '{font_path}'. Trying basic Arial.")
                font_path = None

            if not font_path:
                try:
                    arial_font_path = "arial.ttf" 
                    font = ImageFont.truetype(arial_font_path, scaled_size)
                    _font_cache[cache_key] = font
                    print(f"WARNING: Font '{styled_font_filename}' not found or failed. Using basic Arial.")
                    return font
                except IOError:
                    print(f"WARNING: Basic Arial font failed. Using tiny system default.")
                    # *** THIS IS THE FIX: No 'size' argument ***
                    font = ImageFont.load_default() 
                    _font_cache[cache_key] = font
                    return font
            
            print("WARNING: Reached unexpected fallback. Using tiny system default.")
            # *** THIS IS THE FIX: No 'size' argument ***
            font = ImageFont.load_default() 
            _font_cache[cache_key] = font
            return font
        # --- End of get_scaled_font ---

        custom_fields = {field.field_name: field for field in template_model.fields}
        card_data = {}
        # (card_data setup remains the same)
        if isinstance(person, Student):
            card_data = { 'name': person.name.upper(), 'class_info': f"{person.class_name}-{person.section}", 'roll_number': person.roll_number, 'blood_group': person.blood_group or 'N/A', 'father_name': person.father_name, 'mother_name': person.mother_name, 'contact_info': person.contact_info, 'address': person.address or 'N/A', 'session_year': person.session_year or '2025-2026', 'date_of_birth': person.date_of_birth.strftime('%d-%m-%Y') if person.date_of_birth else 'N/A' }
        elif isinstance(person, Faculty):
            card_data = { 'name': person.name.upper(), 'date_of_birth': person.date_of_birth.strftime('%d.%m.%Y') if person.date_of_birth else 'N/A', 'father_name': person.father_name or 'N/A', 'designation': person.designation or 'N/A', 'employee_id': person.employee_id or 'N/A', 'employment_type': person.employment_type or 'N/A', 'blood_group': person.blood_group or 'N/A', 'contact_info': person.contact_info or 'N/A', 'address': person.address or 'N/A', 'valid_upto': person.valid_upto or 'N/A' }

        draw = ImageDraw.Draw(template)
        # (Text drawing loop remains the same)
        for field_name, value in card_data.items():
            field_info = custom_fields.get(field_name)
            if field_info and field_info.is_active and value:
                font_size = field_info.font_size or 16
                x_pos = field_info.x_position or 0
                y_pos = field_info.y_position or 0
                font = get_scaled_font(font_size, field_info.font_family, field_info.is_bold, field_info.is_italic)
                color = tuple(int(field_info.font_color[i:i+2], 16) for i in (1, 3, 5)) if field_info.font_color.startswith('#') else (0, 0, 0)
                x, y = int(x_pos * scale), int(y_pos * scale)
                anchor = "lt"
                if field_info.text_alignment == 'center': anchor = "mt"
                elif field_info.text_alignment == 'right': anchor = "rt"
                if field_name == 'address':
                    max_line_width = int(200 * scale)
                    lines = []
                    words = str(value).split()
                    if words:
                        current_line = words[0]
                        for word in words[1:]:
                            if font.getbbox(current_line + ' ' + word)[2] <= max_line_width:
                                current_line += ' ' + word
                            else:
                                lines.append(current_line)
                                current_line = word
                        lines.append(current_line)
                        line_height = font.getbbox("A")[3]
                        line_spacing = int(4 * scale)
                        for i, line in enumerate(lines):
                            draw_y = y + (i * (line_height + line_spacing))
                            draw.text((x, draw_y), line, font=font, fill=color, anchor=anchor)
                else:
                    draw.text((x, y), str(value), font=font, fill=color, anchor=anchor)

        resampling_filter = Image.Resampling.BICUBIC
        # (Photo pasting loop remains the same)
        photo_fields = {'photo': person.photo_path}
        if isinstance(person, Student):
             photo_fields.update({'father_photo': person.father_photo_path, 'mother_photo': person.mother_photo_path})
        for field_name, photo_path in photo_fields.items():
            field_info = custom_fields.get(field_name)
            if field_info and field_info.is_active and photo_path and os.path.exists(photo_path):
                x = int((field_info.x_position or 0) * scale)
                y = int((field_info.y_position or 0) * scale)
                width = int((field_info.width or 150) * scale)
                height = int((field_info.height or 180) * scale)
                with Image.open(photo_path) as photo:
                    template.paste(photo.resize((width, height), resampling_filter), (x, y))

        # (QR code pasting loop remains the same)
        qr_info = custom_fields.get('qr_code')
        if qr_info and qr_info.is_active and person.qr_code_path and os.path.exists(person.qr_code_path):
            x = int((qr_info.x_position or 0) * scale)
            y = int((qr_info.y_position or 0) * scale)
            width = int((qr_info.width or 150) * scale)
            height = int((qr_info.height or 150) * scale)
            with Image.open(person.qr_code_path) as qr_img:
                template.paste(qr_img.resize((width, height), resampling_filter), (x, y))
        
        # Save to buffer
        template.save(output_buffer, format='PNG', dpi=(300, 300))

    except Exception as e:
        person_identifier = person.roll_number if isinstance(person, Student) else person.employee_id if isinstance(person, Faculty) else 'Unknown'
        print(f"ERROR generating card for {type(person).__name__} ID {person_identifier}: {e}")
        pass

def create_bulk_pdf(students_or_faculty, template_model, base_template_img, output_path_or_buffer, layout='single', card_type='student'):
    """
    Optimized function to generate a PDF containing multiple ID cards.
    It now RECEIVES the pre-loaded template model and image object.
    """
    
    if not template_model:
        c = canvas.Canvas(output_path_or_buffer, pagesize=A4)
        c.drawString(50, 800, f"Error: No template model provided.")
        c.save()
        return
    
    if not base_template_img:
        c = canvas.Canvas(output_path_or_buffer, pagesize=A4)
        c.drawString(50, 800, f"Error: No template image provided.")
        c.save()
        return
    
    is_landscape_card = card_type == 'faculty' 
    card_w_mm, card_h_mm = (87, 55) if is_landscape_card else (55, 87)

    pagesize = landscape(A4) if layout == '10_per_sheet' else A4
    c = canvas.Canvas(output_path_or_buffer, pagesize=pagesize)
    width, height = pagesize

    # Layout logic (now correctly 5x2 for both)
    if layout == '10_per_sheet':
        card_w, card_h = card_w_mm * mm, card_h_mm * mm
        cols, rows = (5, 2)
        gap_x, gap_y = 5 * mm, 5 * mm
        total_w, total_h = (cols * card_w) + ((cols - 1) * gap_x), (rows * card_h) + ((rows - 1) * gap_y)
        margin_x, margin_y = (width - total_w) / 2, (height - total_h) / 2
        cards_per_page = cols * rows
    else:
        card_w, card_h = card_w_mm * mm, card_h_mm * mm
        cards_per_page = 1
        cols = 1 

    card_count = 0
    for person in students_or_faculty:
        buffer = io.BytesIO()
        # We pass the pre-loaded image and model to the generation function
        create_id_card_for_template(person, template_model, base_template_img, buffer)
        buffer.seek(0)
        
        if buffer.getbuffer().nbytes > 0:
            if card_count > 0 and card_count % cards_per_page == 0:
                c.showPage()
            
            if layout == '10_per_sheet':
                row = (card_count % cards_per_page) // cols
                col = (card_count % cards_per_page) % cols
                x, y = margin_x + (col * (card_w + gap_x)), height - margin_y - ((row + 1) * card_h) - (row * gap_y)
            else:
                x, y = (width - card_w) / 2, (height - card_h) / 2
            c.drawImage(ImageReader(buffer), x, y, card_w, card_h, preserveAspectRatio=True, anchor='c')
            card_count += 1
        else:
            print(f"Warning: Failed to generate card image for person ID {person.id if hasattr(person, 'id') else 'N/A'}")

    if card_count == 0:
        c.drawString(50, height - 50, "No valid cards could be generated.")

    c.save()

def process_excel_upload(file_path):
    """Process an Excel or CSV file and return its content as a list of dictionaries."""
    try:
        df = pd.read_csv(file_path, dtype=str) if file_path.endswith('.csv') else pd.read_excel(file_path, dtype=str)
        df.columns = [c.lower().replace(' ', '_') for c in df.columns]
        if 'date_of_birth' in df.columns:
            df['date_of_birth'] = pd.to_datetime(df['date_of_birth'], errors='coerce').dt.date
        if 'expiry_date' in df.columns:
            df['expiry_date'] = pd.to_datetime(df['expiry_date'], errors='coerce').dt.date
        if 'date_of_joining' in df.columns:
            df['date_of_joining'] = pd.to_datetime(df['date_of_joining'], errors='coerce').dt.date
        df.fillna('', inplace=True)
        return df.to_dict('records')
    except Exception as e:
        print(f"Error processing Excel/CSV file: {e}")
        return []

# --- OPTIMIZATION: Clear cache when module is reloaded (optional, for development) ---
# import sys
# if 'utils' in sys.modules:
#     _template_cache.clear()
#     _font_cache.clear()