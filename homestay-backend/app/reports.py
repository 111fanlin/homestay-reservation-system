# ============================================
# 统计报表模块：数据统计、图表数据、Excel导出
# ============================================
from flask import Blueprint, request, send_file
from app import db
from app.models import Order, Room, User
from app.utils import response, login_required, role_required
from sqlalchemy import func, extract
from datetime import datetime
import pandas as pd
from io import BytesIO

reports_bp = Blueprint('reports', __name__)

@reports_bp.route('/dashboard', methods=['GET'])
@role_required([3])
def dashboard():
    """管理后台首页统计数据"""
    # 总房源数
    total_rooms = Room.query.count()
    # 总订单数
    total_orders = Order.query.count()
    # 总用户数
    total_users = User.query.count()
    # 总营收（已支付/已确认/已入住/已退房）
    total_revenue = db.session.query(func.sum(Order.total_price)).filter(
        Order.status.in_(['paid', 'confirmed', 'checked_in', 'checked_out'])
    ).scalar() or 0

    return response(200, '获取成功', {
        'total_rooms': total_rooms,
        'total_orders': total_orders,
        'total_users': total_users,
        'total_revenue': float(total_revenue)
    })

@reports_bp.route('/city_stats', methods=['GET'])
@role_required([3])
def city_stats():
    """各城市房源数量统计（ECharts柱状图数据）"""
    result = db.session.query(
        Room.city,
        func.count(Room.room_id).label('count')
    ).filter(Room.is_approved == 1).group_by(Room.city).all()

    return response(200, '获取成功', {
        'categories': [r.city for r in result],
        'data': [r.count for r in result]
    })

@reports_bp.route('/order_status_stats', methods=['GET'])
@role_required([3])
def order_status_stats():
    """订单状态分布（ECharts饼图数据）"""
    result = db.session.query(
        Order.status,
        func.count(Order.order_id).label('count')
    ).group_by(Order.status).all()

    return response(200, '获取成功', {
        'data': [{'name': r.status, 'value': r.count} for r in result]
    })

@reports_bp.route('/monthly_revenue', methods=['GET'])
@role_required([3])
def monthly_revenue():
    """月度营收趋势（ECharts折线图数据）"""
    result = db.session.query(
        extract('year', Order.check_in).label('year'),
        extract('month', Order.check_in).label('month'),
        func.sum(Order.total_price).label('revenue')
    ).filter(
        Order.status.in_(['paid', 'confirmed', 'checked_in', 'checked_out'])
    ).group_by('year', 'month').order_by('year', 'month').all()

    return response(200, '获取成功', {
        'categories': [f"{int(r.year)}-{int(r.month):02d}" for r in result],
        'data': [float(r.revenue) for r in result]
    })

@reports_bp.route('/export/orders', methods=['GET'])
@role_required([3])
def export_orders():
    """导出订单Excel"""
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')

    query = Order.query.join(Room).join(User, Order.guest_id == User.user_id)

    if start_date:
        query = query.filter(Order.check_in >= start_date)
    if end_date:
        query = query.filter(Order.check_in <= end_date)

    orders = query.all()

    # 构造DataFrame
    data = []
    for o in orders:
        data.append({
            '订单ID': o.order_id,
            '房间名称': o.room.room_name if o.room else '',
            '城市': o.room.city if o.room else '',
            '游客姓名': o.guest_name,
            '入住日期': o.check_in.strftime('%Y-%m-%d') if o.check_in else '',
            '退房日期': o.check_out.strftime('%Y-%m-%d') if o.check_out else '',
            '晚数': o.nights,
            '总价': float(o.total_price),
            '状态': o.status,
            '下单时间': o.created_at.strftime('%Y-%m-%d %H:%M:%S') if o.created_at else ''
        })

    df = pd.DataFrame(data)

    # 写入内存
    output = BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='订单报表')
    output.seek(0)

    return send_file(
        output,
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        as_attachment=True,
        download_name=f'订单报表_{datetime.now().strftime("%Y%m%d")}.xlsx'
    )
