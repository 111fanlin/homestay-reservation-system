# ============================================
# 房源模块：搜索、详情、发布、编辑、管理
# ============================================
from flask import Blueprint, request
from app import db
from app.models import Room, User
from app.utils import response, login_required, role_required, get_current_user
from sqlalchemy import text

rooms_bp = Blueprint('rooms', __name__)

@rooms_bp.route('', methods=['GET'])
def list_rooms():
    """搜索房源列表（游客/房东/管理员均可）"""
    # 查询参数
    city = request.args.get('city', '')
    check_in = request.args.get('check_in')
    check_out = request.args.get('check_out')
    min_price = request.args.get('min_price', type=float)
    max_price = request.args.get('max_price', type=float)
    capacity = request.args.get('capacity', type=int)
    page = request.args.get('page', 1, type=int)
    size = request.args.get('size', 10, type=int)

    # 基础查询：只查已审核通过且可用的
    query = Room.query.filter_by(is_approved=1, status='available')

    if city:
        query = query.filter(Room.city.like(f'%{city}%'))
    if min_price is not None:
        query = query.filter(Room.price_per_night >= min_price)
    if max_price is not None:
        query = query.filter(Room.price_per_night <= max_price)
    if capacity:
        query = query.filter(Room.capacity >= capacity)

    # 分页
    pagination = query.paginate(page=page, per_page=size, error_out=False)
    rooms = pagination.items

    # 构造返回数据
    data = {
        'total': pagination.total,
        'pages': pagination.pages,
        'current': page,
        'list': [{
            'room_id': r.room_id,
            'room_name': r.room_name,
            'room_type': r.room_type,
            'city': r.city,
            'address': r.address,
            'price_per_night': float(r.price_per_night),
            'capacity': r.capacity,
            'room_area': r.room_area,
            'status': r.status,
            'host_name': r.host.real_name if r.host else None
        } for r in rooms]
    }

    return response(200, '获取成功', data)

@rooms_bp.route('/<int:room_id>', methods=['GET'])
def get_room(room_id):
    """获取房源详情"""
    room = Room.query.get(room_id)
    if not room:
        return response(404, '房源不存在')

    return response(200, '获取成功', {
        'room_id': room.room_id,
        'room_name': room.room_name,
        'room_type': room.room_type,
        'city': room.city,
        'address': room.address,
        'price_per_night': float(room.price_per_night),
        'capacity': room.capacity,
        'room_area': room.room_area,
        'status': room.status,
        'description': room.description,
        'host_name': room.host.real_name if room.host else None,
        'host_phone': room.host.phone if room.host else None
    })

@rooms_bp.route('', methods=['POST'])
@login_required
def create_room():
    """发布房源（仅房东）"""
    user = request.current_user
    if user.role_id != 2:  # 2=房东
        return response(403, '仅房东可发布房源')

    data = request.get_json()
    room = Room(
        host_id=user.user_id,
        room_name=data.get('room_name'),
        room_type=data.get('room_type'),
        city=data.get('city'),
        address=data.get('address'),
        price_per_night=data.get('price_per_night'),
        capacity=data.get('capacity', 2),
        room_area=data.get('room_area'),
        description=data.get('description'),
        is_approved=0  # 默认待审核
    )
    db.session.add(room)
    db.session.commit()

    return response(200, '发布成功，等待审核', {'room_id': room.room_id})

@rooms_bp.route('/my', methods=['GET'])
@login_required
def my_rooms():
    """我的房源（房东）"""
    user = request.current_user
    if user.role_id != 2:
        return response(403, '权限不足')

    page = request.args.get('page', 1, type=int)
    size = request.args.get('size', 10, type=int)

    pagination = Room.query.filter_by(host_id=user.user_id).paginate(
        page=page, per_page=size, error_out=False
    )

    return response(200, '获取成功', {
        'total': pagination.total,
        'list': [{
            'room_id': r.room_id,
            'room_name': r.room_name,
            'city': r.city,
            'price_per_night': float(r.price_per_night),
            'status': r.status,
            'is_approved': r.is_approved
        } for r in pagination.items]
    })
