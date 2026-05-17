from flask import Flask

# 这是创建Flask应用的工厂函数，后面会在这里做更多初始化配置
def create_app():
    app = Flask(__name__)
    
    # 注册路由蓝图（稍后会在routes.py中定义）
    from app.routes import main_bp
    app.register_blueprint(main_bp)
    
    return app
