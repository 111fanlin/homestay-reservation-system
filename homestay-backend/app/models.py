# ============================================
# SQLAlchemy ORM模型
# 对应数据库中的8张表
# ============================================
from app import db
from datetime import datetime

class Role(db.Model):
    """角色表"""
    __tablename__ = 'roles'
    role_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    role_name = db.Column(db.String(20), unique=True, nullable=False)
    description = db.Column(db.String(255))

    users = db.relationship('User', backref='role', lazy=True)

class User(db.Model):
    """用户表"""
    __tablename__ = 'users'
    user_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    real_name = db.Column(db.String(50))
    role_id = db.Column(db.Integer, db.ForeignKey('roles.role_id'), nullable=False)
    phone = db.Column(db.String(20))
    email = db.Column(db.String(100))
    status = db.Column(db.SmallInteger, default=1)  # 0禁用 1正常
    created_at = db.Column(db.DateTime, default=datetime.now)

class Room(db.Model):
    """房间表"""
    __tablename__ = 'rooms'
    room_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    host_id = db.Column(db.Integer, db.ForeignKey('users.user_id'), nullable=False)
    room_name = db.Column(db.String(100), nullable=False)
    room_type = db.Column(db.String(50), nullable=False)
    city = db.Column(db.String(50))
    address = db.Column(db.String(255))
    price_per_night = db.Column(db.Numeric(10, 2), nullable=False)
    capacity = db.Column(db.Integer, default=2)
    room_area = db.Column(db.Integer)
    status = db.Column(db.Enum('available', 'booked', 'maintenance', 'offline'), default='available')
    description = db.Column(db.Text)
    created_at = db.Column(db.Date)
    is_approved = db.Column(db.SmallInteger, default=0)  # 0待审核 1已通过

    host = db.relationship('User', backref='rooms', lazy=True)

class Order(db.Model):
    """订单表"""
    __tablename__ = 'orders'
    order_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    room_id = db.Column(db.Integer, db.ForeignKey('rooms.room_id'), nullable=False)
    guest_id = db.Column(db.Integer, db.ForeignKey('users.user_id'), nullable=False)
    check_in = db.Column(db.Date, nullable=False)
    check_out = db.Column(db.Date, nullable=False)
    nights = db.Column(db.Integer, nullable=False)
    total_price = db.Column(db.Numeric(10, 2), nullable=False)
    status = db.Column(db.Enum('pending', 'paid', 'confirmed', 'checked_in', 'checked_out', 'cancelled'), default='pending')
    guest_name = db.Column(db.String(50))
    guest_phone = db.Column(db.String(20))
    remark = db.Column(db.String(255))
    pay_time = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.now)

    room = db.relationship('Room', backref='orders', lazy=True)
    guest = db.relationship('User', backref='orders', lazy=True)

class Payment(db.Model):
    """支付记录表"""
    __tablename__ = 'payments'
    pay_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    order_id = db.Column(db.Integer, db.ForeignKey('orders.order_id'), nullable=False)
    pay_amount = db.Column(db.Numeric(10, 2), nullable=False)
    pay_method = db.Column(db.Enum('alipay', 'wechat', 'card'), nullable=False)
    pay_status = db.Column(db.Enum('pending', 'success', 'failed'), default='pending')
    pay_time = db.Column(db.DateTime)
    transaction_no = db.Column(db.String(64), unique=True)

class Review(db.Model):
    """评价表"""
    __tablename__ = 'reviews'
    review_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    order_id = db.Column(db.Integer, db.ForeignKey('orders.order_id'), nullable=False)
    room_id = db.Column(db.Integer, db.ForeignKey('rooms.room_id'), nullable=False)
    guest_id = db.Column(db.Integer, db.ForeignKey('users.user_id'), nullable=False)
    rating = db.Column(db.Integer, nullable=False)
    content = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.now)

class OrderLog(db.Model):
    """订单状态日志表"""
    __tablename__ = 'order_logs'
    log_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    order_id = db.Column(db.Integer, db.ForeignKey('orders.order_id'), nullable=False)
    action = db.Column(db.String(50), nullable=False)
    operator_id = db.Column(db.Integer)
    remark = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.now)

class OperationLog(db.Model):
    """系统操作日志表"""
    __tablename__ = 'operation_logs'
    log_id = db.Column(db.BigInteger, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.user_id'))
    action = db.Column(db.String(100), nullable=False)
    ip_address = db.Column(db.String(50))
    created_at = db.Column(db.DateTime, default=datetime.now)
