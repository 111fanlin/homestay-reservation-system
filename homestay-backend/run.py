# ============================================
# 启动入口
# 运行: python run.py
# ============================================
from app import create_app, db
from app.models import Role, User, Room, Order, Payment, Review, OrderLog, OperationLog

app = create_app()

@app.shell_context_processor
def make_shell_context():
    """Flask shell 自动导入模型"""
    return {
        'db': db,
        'Role': Role,
        'User': User,
        'Room': Room,
        'Order': Order,
        'Payment': Payment,
        'Review': Review,
        'OrderLog': OrderLog,
        'OperationLog': OperationLog
    }

if __name__ == '__main__':
    # 开发模式，自动重载
    app.run(host='0.0.0.0', port=5000, debug=True)
