# ============================================
# 工具函数：统一响应、JWT、权限装饰器
# ============================================
from functools import wraps
from flask import jsonify, request, current_app
import jwt
from datetime import datetime, timedelta
from app.models import User

def response(code=200, message='success', data=None):
    """统一JSON响应格式"""
    return jsonify({
        'code': code,
        'message': message,
        'data': data
    })

def generate_token(user_id, role_id):
    """生成JWT Token"""
    payload = {
        'user_id': user_id,
        'role_id': role_id,
        'exp': datetime.utcnow() + timedelta(seconds=current_app.config['JWT_EXPIRATION_DELTA'])
    }
    return jwt.encode(payload, current_app.config['SECRET_KEY'], algorithm='HS256')

def decode_token(token):
    """解析JWT Token"""
    try:
        payload = jwt.decode(token, current_app.config['SECRET_KEY'], algorithms=['HS256'])
        return payload
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None

def get_current_user():
    """从请求头获取当前登录用户"""
    auth_header = request.headers.get('Authorization', '')
    if not auth_header.startswith('Bearer '):
        return None
    token = auth_header[7:]
    payload = decode_token(token)
    if not payload:
        return None
    return User.query.get(payload.get('user_id'))

def login_required(f):
    """登录校验装饰器"""
    @wraps(f)
    def decorated(*args, **kwargs):
        user = get_current_user()
        if not user:
            return response(401, '请先登录')
        request.current_user = user
        return f(*args, **kwargs)
    return decorated

def role_required(allowed_roles):
    """角色权限装饰器
    用法: @role_required([1, 2])  # 仅允许角色ID为1或2的用户访问
    """
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            user = get_current_user()
            if not user:
                return response(401, '请先登录')
            if user.role_id not in allowed_roles:
                return response(403, '权限不足')
            request.current_user = user
            return f(*args, **kwargs)
        return decorated
    return decorator

def log_operation(action):
    """记录操作日志（装饰器）"""
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            from app import db
            from app.models import OperationLog
            result = f(*args, **kwargs)
            user = getattr(request, 'current_user', None)
            try:
                log = OperationLog(
                    user_id=user.user_id if user else None,
                    action=action,
                    ip_address=request.remote_addr
                )
                db.session.add(log)
                db.session.commit()
            except:
                db.session.rollback()
            return result
        return decorated
    return decorator
