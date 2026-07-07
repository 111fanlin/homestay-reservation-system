# ============================================
# 订单模块：提交、支付、查询、取消、状态流转
# 核心：调用存储过程 sp_create_booking 进行冲突检测和事务控制
# ============================================
from flask import Blueprint, request
from app import db
from app.models import Order, Room, User
from app.utils import response, login_required, role_required
from sqlalchemy import text
from datetime import datetime

orders_bp = Blueprint('orders', __name__)

@orders_bp.route('', methods=['POST'])
@login_required
def create_order():
    """提交订单（游客）—— 调用存储过程进行冲突检测"""
    user = request.current_user
    if user.role_id != 1:  # 1=游客
        return response(403, '仅游客可提交订单')

    data = request.get_json()
    room_id = data.get('room_id')
    check_in = data.get('check_in')
    check_out = data.get('check_out')
    guest_name = data.get('guest_name')
    guest_phone = data.get('guest_phone')
    remark = data.get('remark', '')

    if not all([room_id, check_in, check_out, guest_name, guest_phone]):
        return response(400, '请填写完整信息')

    # 调用存储过程 sp_create_booking 创建订单（含事务和冲突检测）
    try:
        result = db.session.execute(
            text("CALL sp_create_booking(:room_id, :guest_id, :check_in, :check_out, :guest_name, :guest_phone, :remark, @order_id, @result)"),
            {
                'room_id': room_id,
                'guest_id': user.user_id,
                'check_in': check_in,
                'check_out': check_out,
                'guest_name': guest_name,
                'guest_phone': guest_phone,
                'remark': remark
            }
        )

        # 获取输出参数
        out_result = db.session.execute(text("SELECT @order_id as order_id, @result as result")).fetchone()
        order_id = out_result.order_id
        result_msg = out_result.result

        if order_id == -1:
            return response(400, result_msg)

        return response(200, result_msg, {'order_id': order_id})

    except Exception as e:
        db.session.rollback()
        return response(500, f'订单创建失败: {str(e)}')

@orders_bp.route('/my', methods=['GET'])
@login_required
def my_orders():
    """我的订单（游客/房东）"""
    user = request.current_user
    page = request.args.get('page', 1, type=int)
    size = request.args.get('size', 10, type=int)
    status = request.args.get('status')

    # 游客查自己的订单，房东查自己房源的订单
    if user.role_id == 1:  # 游客
        query = Order.query.filter_by(guest_id=user.user_id)
    elif user.role_id == 2:  # 房东
        query = Order.query.join(Room).filter(Room.host_id == user.user_id)
    else:
        return response(403, '权限不足')

    if status:
        query = query.filter(Order.status == status)

    query = query.order_by(Order.created_at.desc())
    pagination = query.paginate(page=page, per_page=size, error_out=False)

    return response(200, '获取成功', {
        'total': pagination.total,
        'list': [{
            'order_id': o.order_id,
            'room_name': o.room.room_name if o.room else None,
            'city': o.room.city if o.room else None,
            'check_in': o.check_in.strftime('%Y-%m-%d') if o.check_in else None,
            'check_out': o.check_out.strftime('%Y-%m-%d') if o.check_out else None,
            'nights': o.nights,
            'total_price': float(o.total_price),
            'status': o.status,
            'guest_name': o.guest_name,
            'created_at': o.created_at.strftime('%Y-%m-%d %H:%M:%S') if o.created_at else None
        } for o in pagination.items]
    })

@orders_bp.route('/<int:order_id>/pay', methods=['PUT'])
@login_required
def pay_order(order_id):
    """支付订单（游客）—— 触发器自动更新房间状态"""
    user = request.current_user

    order = Order.query.get(order_id)
    if not order:
        return response(404, '订单不存在')
    if order.guest_id != user.user_id:
        return response(403, '无权操作')
    if order.status != 'pending':
        return response(400, '订单状态错误')

    data = request.get_json()
    pay_method = data.get('pay_method', 'alipay')

    # 更新订单状态（触发器会自动更新房间状态）
    order.status = 'paid'
    order.pay_time = datetime.now()
    db.session.commit()

    return response(200, '支付成功', {'order_id': order_id})

@orders_bp.route('/<int:order_id>/cancel', methods=['PUT'])
@login_required
def cancel_order(order_id):
    """取消订单（游客）—— 触发器自动释放房间"""
    user = request.current_user

    order = Order.query.get(order_id)
    if not order:
        return response(404, '订单不存在')
    if order.guest_id != user.user_id:
        return response(403, '无权操作')
    if order.status not in ['pending', 'paid']:
        return response(400, '当前状态不可取消')

    order.status = 'cancelled'
    db.session.commit()

    return response(200, '取消成功', {'order_id': order_id})

@orders_bp.route('/<int:order_id>/status', methods=['PUT'])
@login_required
def update_status(order_id):
    """更新订单状态（房东：确认/入住/退房）"""
    user = request.current_user
    if user.role_id != 2:
        return response(403, '仅房东可操作')

    data = request.get_json()
    new_status = data.get('status')

    order = Order.query.get(order_id)
    if not order:
        return response(404, '订单不存在')

    # 验证状态流转合法性
    valid_transitions = {
        'paid': ['confirmed'],
        'confirmed': ['checked_in'],
        'checked_in': ['checked_out']
    }

    if order.status not in valid_transitions or new_status not in valid_transitions.get(order.status, []):
        return response(400, '状态流转非法')

    order.status = new_status
    db.session.commit()

    return response(200, '状态更新成功', {'order_id': order_id, 'status': new_status})
