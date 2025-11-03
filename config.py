import os

DB_HOST = os.getenv("DB_HOST", "db")
DB_PORT = int(os.getenv("DB_PORT", 3306))
DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
DB_NAME = os.getenv("DB_NAME", "resume_ai")

UPLOAD_FOLDER = os.getenv("UPLOAD_FOLDER", "/app/resumes")
ALLOWED_EXTENSIONS = set(['pdf','docx'])
SECRET_KEY = os.getenv("SECRET_KEY", "replace-me")
