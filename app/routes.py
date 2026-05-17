#from app.services.docker_service import create_user_environment
from app.services.docker_service import create_user_environment, commit_user_environment, create_share, deploy_from_share
from flask import Blueprint, request
import docker

# 创建一个名为 'main' 的蓝图，未来可按功能模块添加更多蓝图
main_bp = Blueprint('main', __name__)

# 初始化Docker客户端
try:
    client = docker.from_env()
except docker.errors.DockerException:
    client = None
    print("警告：无法连接到Docker引擎！")

@main_bp.route('/')
def hello():
    return 'dockergo is running inside Docker!'

@main_bp.route('/docker-info')
def docker_info():
    """验证Docker API是否可用"""
    if client is None:
        return {"status": "error", "message": "无法连接到Docker"}
    try:
        info = client.info()
        return {
            "status": "ok",
            "containers_running": info['ContainersRunning'],
            "docker_version": info['ServerVersion']
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}
@main_bp.route('/create-env/<int:user_id>')
def create_env(user_id):
    """为新用户创建一个Docker环境"""
    try:
        result = create_user_environment(str(user_id))
        return {
            "status": "success",
            "data": result
        }
    except Exception as e:
        return {
            "status": "error",
            "message": str(e)
        }, 500

@main_bp.route('/create-hot-image/<int:user_id>')
def create_hot_image(user_id):
    """为指定用户创建热镜像"""
    try:
        # 允许用户通过查询参数自定义镜像名和标签
        image_name = request.args.get('name', 'hot-image')
        tag = request.args.get('tag', 'latest')
        
        result = commit_user_environment(str(user_id), image_name, tag)
        return {
            "status": "success",
            "data": result
        }
    except ValueError as e:
        return {"status": "error", "message": str(e)}, 404
    except Exception as e:
        return {"status": "error", "message": str(e)}, 500
@main_bp.route('/share-image/<int:user_id>')
def share_image(user_id):
    """为用户已生成的热镜像创建分享链接"""
    try:
        # 需要用户指定要分享的镜像名和标签
        image_name = request.args.get('name', 'hot-image')
        tag = request.args.get('tag', 'latest')
        full_image = f"user-{user_id}-{image_name}:{tag}"
        
        result = create_share(full_image, str(user_id))
        
        # 构造完整的分享 URL（供用户复制发送）
        share_url = f"{request.host_url}share/{result['share_code']}"
        result['share_url'] = share_url
        
        return {"status": "success", "data": result}
    except ValueError as e:
        return {"status": "error", "message": str(e)}, 404
    except Exception as e:
        return {"status": "error", "message": str(e)}, 500

@main_bp.route('/share/<share_code>')
def use_share(share_code):
    """通过分享码部署环境"""
    # 接收方可以指定自己的用户ID，也可以自动生成
    new_user_id = request.args.get('user_id', '99')  # 默认给一个临时ID
    try:
        result = deploy_from_share(share_code, new_user_id)
        return {"status": "success", "data": result}
    except ValueError as e:
        return {"status": "error", "message": str(e)}, 404
    except Exception as e:
        return {"status": "error", "message": str(e)}, 500
