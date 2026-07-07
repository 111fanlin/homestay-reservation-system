# ============================================
# 认证模块：注册、登录、获取用户信息
# ============================================
from flask import Blueprint, request
from app import db
from app.models import User, Role
from app.utils import response, generate_token
import hashlib

auth_bp = Blueprint('auth', __name__)

def md5_hash(password):
    """MD5加密（与数据库中密码一致）"""
    return hashlib.md5(password.encode()).hexdigest()

@auth_bp.route('/register', methods=['POST'])
def register():
    """用户注册"""
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')
    real_name = data.get('real_name')
    role_id = data.get('role_id', 1)  # 默认游客
    phone = data.get('phone')
    email = data.get('email')

    if not username or not password:
        return response(400, '用户名和密码不能为空')

    if User.query.filter_by(username=username).first():
        return response(400, '用户名已存在')

    user = User(
        username=username,
        password_hash=md5_hash(password),
        real_name=real_name,
        role_id=role_id,
        phone=phone,
        email=email
    )
    db.session.add(user)
    db.session.commit()

    return response(200, '注册成功', {'user_id': user.user_id})

@auth_bp.route('/login', methods=['POST'])
def login():
    """用户登录"""
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')

    if not username or not password:
        return response(400, '用户名和密码不能为空')

    user = User.query.filter_by(username=username).first()
    if not user or user.password_hash != md5_hash(password):
        return response(401, '用户名或密码错误')

    if user.status == 0:
        return response(403, '账号已被禁用')

    token = generate_token(user.user_id, user.role_id)

    return response(200, '登录成功', {
        'token': token,
        'user': {
            'user_id': user.user_id,
            'username': user.username,
            'real_name': user.real_name,
            'role_id': user.role_id,
            'role_name': user.role.role_name if user.role else None
        }
    })

@auth_bp.route('/profile', methods=['GET'])
def profile():
    """获取当前用户信息（需要登录）"""
    from app.utils import login_required, get_current_user
    user = get_current_user()
    if not user:
        return response(401, '请先登录')

    return response(200, '获取成功', {
        'user_id': user.user_id,
        'username': user.username,
        'real_name': user.real_name,
        'role_id': user.role_id,
        'role_name': user.role.role_name if user.role else None,
        'phone': user.phone,
        'email': user.email
    })
