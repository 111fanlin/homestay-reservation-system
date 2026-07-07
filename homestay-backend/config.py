# ============================================
# 配置文件
# 数据库连接、JWT密钥等
# ============================================
import os

class Config:
    # MySQL数据库配置（根据你的环境修改）
    SQLALCHEMY_DATABASE_URI = os.getenv(
        'DATABASE_URL', 
        'mysql+pymysql://root:你的密码@localhost:3306/homestay_db?charset=utf8mb4'
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # JWT密钥（生产环境要改）
    SECRET_KEY = os.getenv('SECRET_KEY', 'homestay-secret-key-2026')
    JWT_EXPIRATION_DELTA = 86400  # token有效期24小时

    # 分页默认配置
    DEFAULT_PAGE_SIZE = 10
    MAX_PAGE_SIZE = 100
