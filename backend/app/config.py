import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    """Application configuration class"""
    
    # Basic configuration
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key')
    
    # Database configuration
    SQLALCHEMY_DATABASE_URI = os.getenv('DATABASE_URL', 'mysql+pymysql://root:password@localhost:3306/campus_repair')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ECHO = False
    
    # JWT configuration
    JWT_SECRET_KEY = os.getenv('JWT_SECRET_KEY', 'jwt-secret-key')
    JWT_ACCESS_TOKEN_EXPIRES = int(os.getenv('JWT_ACCESS_TOKEN_EXPIRES', 3600))
    
    # DeepSeek API configuration
    DEEPSEEK_API_BASE = os.getenv('DEEPSEEK_API_BASE', 'https://api.scnet.cn/api/llm/v1')
    DEEPSEEK_API_KEY = os.getenv('DEEPSEEK_API_KEY', 'sk-REDACTED=')
    DEEPSEEK_MODEL = os.getenv('DEEPSEEK_MODEL', 'DeepSeek-V4-Flash')
    
    # File upload configuration
    BASE_DIR = os.path.abspath(os.path.dirname(os.path.dirname(__file__)))
    _upload_folder_env = os.getenv('UPLOAD_FOLDER')
    if _upload_folder_env and not os.path.isabs(_upload_folder_env):
        # If env var is relative path, convert to absolute
        UPLOAD_FOLDER = os.path.join(BASE_DIR, _upload_folder_env)
    else:
        # Use env var as-is (absolute path) or default to absolute path
        UPLOAD_FOLDER = _upload_folder_env or os.path.join(BASE_DIR, 'uploads')
    MAX_CONTENT_LENGTH = int(os.getenv('MAX_CONTENT_LENGTH', 100 * 1024 * 1024))  # 100MB
    ALLOWED_EXTENSIONS = set(os.getenv('ALLOWED_EXTENSIONS', 'jpg,jpeg,png,gif').split(','))
    
    # CORS configuration
    CORS_ORIGINS = os.getenv('CORS_ORIGINS', 'http://localhost:5173').split(',')
