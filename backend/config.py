import os
from dotenv import load_dotenv

load_dotenv()

def _require_env(key: str) -> str:
    value = os.getenv(key)
    if not value:
        raise ValueError(f"Required environment variable '{key}' is not set. Add it to your .env file.")
    return value


class Config:
    """Base configuration"""
    SECRET_KEY = _require_env('SESSION_SECRET')
    SESSION_TYPE = 'filesystem'
    PERMANENT_SESSION_LIFETIME = 24 * 60 * 60  # 24 hours
    SESSION_COOKIE_SECURE = os.getenv('NODE_ENV') == 'production'
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    JSONIFY_PRETTYPRINT_REGULAR = True
    MAX_CONTENT_LENGTH = 50 * 1024 * 1024  # 50 MB upload limit

    # Application
    APP_NAME = os.getenv('APP_NAME', 'Sigorta Dashboard API')
    PORT = int(os.getenv('PORT', 3000))
    ENV = os.getenv('NODE_ENV', 'development')
    APP_PASSWORD = _require_env('APP_PASSWORD')

class DevelopmentConfig(Config):
    """Development configuration"""
    DEBUG = True
    TESTING = False

class ProductionConfig(Config):
    """Production configuration"""
    DEBUG = False
    TESTING = False

class TestingConfig(Config):
    """Testing configuration"""
    DEBUG = True
    TESTING = True
    PERMANENT_SESSION_LIFETIME = 60

config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}
