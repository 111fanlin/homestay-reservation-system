# ============================================
# 应用工厂：创建Flask应用实例
# 注册蓝图、配置数据库、启用CORS
# ============================================
from flask import Flask
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
from config import Config

db = SQLAlchemy()

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    # 启用跨域（前后端分离必须）
    CORS(app, resources={r"/api/*": {"origins": "*"}})

    # 初始化数据库
    db.init_app(app)

    # 注册蓝图（模块化路由）
    from app.auth import auth_bp
    from app.rooms import rooms_bp
    from app.orders import orders_bp
    from app.admin import admin_bp
    from app.reports import reports_bp

    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(rooms_bp, url_prefix='/api/rooms')
    app.register_blueprint(orders_bp, url_prefix='/api/orders')
    app.register_blueprint(admin_bp, url_prefix='/api/admin')
    app.register_blueprint(reports_bp, url_prefix='/api/reports')

    # 健康检查接口
    @app.route('/api/health')
    def health():
        return {'code': 200, 'message': '服务运行正常', 'data': None}

    return app
