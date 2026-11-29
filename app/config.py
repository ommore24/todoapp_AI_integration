
# Configuration for the TaskFlow app

import os
from dotenv import load_dotenv

# Load local environment variables.
# Railway environment variables will also be available automatically.
load_dotenv()


class Config:
    """Base configuration class."""

    # General Flask settings
    SECRET_KEY = os.getenv('FLASK_SECRET_KEY')
    DEBUG = os.getenv('FLASK_DEBUG', '0') == '1'

    # MySQL settings
    MYSQL_HOST = os.getenv('DB_HOST')
    MYSQL_PORT = int(os.getenv('DB_PORT', '3306'))
    MYSQL_USER = os.getenv('DB_USER')
    MYSQL_PASSWORD = os.getenv('DB_PASSWORD')
    MYSQL_DB = os.getenv('DB_NAME', 'todo_app_db')
    MYSQL_CURSORCLASS = 'DictCursor'

    # Session security settings
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    SESSION_COOKIE_SECURE = os.getenv('SESSION_COOKIE_SECURE', '0') == '1'

    # Admin settings
    ADMIN_NAME = os.getenv('ADMIN_NAME')
    ADMIN_EMAIL = os.getenv('ADMIN_EMAIL')
    ADMIN_PASSWORD = os.getenv('ADMIN_PASSWORD')
