# worker.py
import os
import time
from app import app, db
from models import BulkPDFJob, Student, Faculty, IDCardTemplate
from utils import create_bulk_pdf
from datetime import datetime
from PIL import Image
import io

def process_pending_job():
    """Finds and processes one pending PDF job."""
    with app.app_context():
        # Find the oldest pending job and lock it
        job = db.session.scalars(
            db.select(BulkPDFJob).filter_by(status='pending').order_by(BulkPDFJob.created_at).with_for_update(skip_locked=True)
        ).first()

        if not job:
            # print("No pending jobs found.") # Optional: can be noisy in logs
            return False # No job was found

        print(f"Processing job {job.id} for card type '{job.card_type}'...")
        job.status = 'processing'
        db.session.commit()

        try:
            # Get the list of IDs from the job
            item_ids = [int(i) for i in job.item_ids.split(',') if i]
            people = []
            
            # Find the correct template model
            template_type = 'faculty' if job.card_type == 'faculty' else 'parent' if job.card_type == 'parent' else 'student'
            template_model = IDCardTemplate.query.filter_by(is_default=True, template_type=template_type).first()
            
            if not template_model:
                raise Exception(f"No default template found for type '{template_type}'")

            # Load the base template image ONCE
            template_path = os.path.join(app.config['UPLOAD_FOLDER'], template_model.template_path)
            if not os.path.exists(template_path):
                raise Exception(f"Template file not found at {template_path}")
            base_template_img = Image.open(template_path).convert('RGBA')

            # Fetch the people to process
            if job.card_type == 'faculty':
                people = Faculty.query.filter(Faculty.id.in_(item_ids)).all()
            else: # Covers 'student' and 'parent'
                people = Student.query.filter(Student.id.in_(item_ids)).all()
            
            if people:
                # Define file paths
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                file_name = f'bulk_{job.card_type}_{job.id}_{timestamp}.pdf'
                # Use absolute path for saving the file
                output_path = os.path.join(app.config['UPLOAD_FOLDER'], 'generated', file_name)
                os.makedirs(os.path.dirname(output_path), exist_ok=True)
                
                # --- IMPORTANT ---
                # We pass the pre-loaded template image to the bulk PDF function
                create_bulk_pdf(people, template_model, base_template_img, output_path, job.layout, job.card_type)
                
                # Update the job record
                job.file_path = os.path.join('generated', file_name) # Store relative path
                job.file_name = file_name
                job.status = 'complete'
                print(f"Job {job.id} completed. File saved to {job.file_path}")
            else:
                job.status = 'failed'
                print(f"Job {job.id} failed: No valid people found for IDs.")

        except Exception as e:
            job.status = 'failed'
            print(f"Job {job.id} failed with error: {e}")
        
        finally:
            db.session.commit()
        
        return True # A job was processed

if __name__ == '__main__':
    print("Starting worker loop...")
    while True:
        try:
            # Process one job at a time to avoid overloading
            job_processed = process_pending_job()
            
            # If no job was found, wait 5 seconds before checking again
            if not job_processed:
                time.sleep(5)
            # If a job WAS processed, immediately check for another one
            # This allows it to churn through a backlog quickly.
            
        except Exception as e:
            print(f"Error in worker loop: {e}")
            time.sleep(15) # Wait longer if there's a major error