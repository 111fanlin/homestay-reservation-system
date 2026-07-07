# ============================================
# 管理后台：用户管理、房源审核、日志查询
# 仅管理员(role_id=3)可访问
# ============================================
from flask import Blueprint, request
from app import db
from app.models import User, Room, OperationLog
from app.utils import response, login_required, role_required

admin_bp = Blueprint('admin', __name__)

@admin_bp.route('/users', methods=['GET'])
@role_required([3])  # 仅管理员
def list_users():
    """用户列表"""
    page = request.args.get('page', 1, type=int)
    size = request.args.get('size', 10, type=int)
    role_id = request.args.get('role_id', type=int)
    status = request.args.get('status', type=int)

    query = User.query
    if role_id:
        query = query.filter_by(role_id=role_id)
    if status is not None:
        query = query.filter_by(status=status)

    pagination = query.paginate(page=page, per_page=size, error_out=False)

    return response(200, '获取成功', {
        'total': pagination.total,
        'list': [{
            'user_id': u.user_id,
            'username': u.username,
            'real_name': u.real_name,
            'role_id': u.role_id,
            'role_name': u.role.role_name if u.role else None,
            'phone': u.phone,
            'email': u.email,
            'status': u.status,
            'created_at': u.created_at.strftime('%Y-%m-%d %H:%M:%S') if u.created_at else None
        } for u in pagination.items]
    })

@admin_bp.route('/users/<int:user_id>', methods=['PUT'])
@role_required([3])
def update_user(user_id):
    """更新用户状态/角色"""
    data = request.get_json()
    user = User.query.get(user_id)
    if not user:
        return response(404, '用户不存在')

    if 'status' in data:
        user.status = data['status']
    if 'role_id' in data:
        user.role_id = data['role_id']

    db.session.commit()
    return response(200, '更新成功')

@admin_bp.route('/rooms/audit', methods=['GET'])
@role_required([3])
def audit_list():
    """待审核房源列表"""
    page = request.args.get('page', 1, type=int)
    size = request.args.get('size', 10, type=int)

    pagination = Room.query.filter_by(is_approved=0).paginate(
        page=page, per_page=size, error_out=False
    )

    return response(200, '获取成功', {
        'total': pagination.total,
        'list': [{
            'room_id': r.room_id,
            'room_name': r.room_name,
            'room_type': r.room_type,
            'city': r.city,
            'price_per_night': float(r.price_per_night),
            'host_name': r.host.real_name if r.host else None,
            'created_at': r.created_at.strftime('%Y-%m-%d') if r.created_at else None
        } for r in pagination.items]
    })

@admin_bp.route('/rooms/<int:room_id>/audit', methods=['PUT'])
@role_required([3])
def audit_room(room_id):
    """审核房源"""
    data = request.get_json()
    is_approved = data.get('is_approved', 0)

    room = Room.query.get(room_id)
    if not room:
        return response(404, '房源不存在')

    room.is_approved = is_approved
    if is_approved == 1:
        room.status = 'available'
    db.session.commit()

    return response(200, '审核完成')

@admin_bp.route('/logs', methods=['GET'])
@role_required([3])
def list_logs():
    """操作日志查询"""
    page = request.args.get('page', 1, type=int)
    size = request.args.get('size', 10, type=int)
    user_id = request.args.get('user_id', type=int)
    action = request.args.get('action', '')

    query = OperationLog.query
    if user_id:
        query = query.filter_by(user_id=user_id)
    if action:
        query = query.filter(OperationLog.action.like(f'%{action}%'))

    query = query.order_by(OperationLog.created_at.desc())
    pagination = query.paginate(page=page, per_page=size, error_out=False)

    return response(200, '获取成功', {
        'total': pagination.total,
        'list': [{
            'log_id': l.log_id,
            'user_id': l.user_id,
            'action': l.action,
            'ip_address': l.ip_address,
            'created_at': l.created_at.strftime('%Y-%m-%d %H:%M:%S') if l.created_at else None
        } for l in pagination.items]
    })
