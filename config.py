import os

from dotenv import load_dotenv

# Load settings from the project's .env file during local development.
load_dotenv()


class Config:
    # Local development fallback. Set SECRET_KEY in .env before deployment.
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-only-change-me")

    # These settings are ready for the shared database connector.
    # Coordinate the variable names with Member 3 when integrating database.py.
    DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
    DB_PORT = int(os.getenv("DB_PORT", "3306"))
    DB_NAME = os.getenv("DB_NAME", "agriconnect_db")
    DB_USER = os.getenv("DB_USER", "")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "")

    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"