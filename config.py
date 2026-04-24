import os
from datetime import timedelta
from pathlib import Path

class Config:
    # Security
    SECRET_KEY = os.environ.get('SECRET_KEY') or os.urandom(24)

    # --- THIS IS THE LINE THAT HAS BEEN FIXED ---
    # It now uses an absolute path, ensuring the database is created inside your project folder.
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'sqlite:///' + os.path.join(os.path.abspath(os.path.dirname(__file__)), 'instance', 'students.db')

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # File Uploads
    UPLOAD_FOLDER = str(Path(__file__).parent / 'static' / 'uploads')
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'pdf', 'csv', 'xlsx'}

    # Session Management
    PERMANENT_SESSION_LIFETIME = timedelta(hours=2)

    def __init__(self):
        # This will now correctly create the folders inside your project directory on the server
        os.makedirs(os.path.join(self.UPLOAD_FOLDER, 'templates'), exist_ok=True)
        os.makedirs(os.path.join(self.UPLOAD_FOLDER, 'photos'), exist_ok=True)
        os.makedirs(os.path.join(self.UPLOAD_FOLDER, 'generated'), exist_ok=True)
        # Create the instance folder for the database
        os.makedirs(os.path.join(os.path.abspath(os.path.dirname(__file__)), 'instance'), exist_ok=True)

    STATIC_URL_PATH = '/static'
    STATIC_FOLDER = str(Path(__file__).parent / 'static')

class DevelopmentConfig(Config):
    DEBUG = True
    ENV = 'development'

class ProductionConfig(Config):
    DEBUG = False
    ENV = 'production'

config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}