# ~/dockergo/app.py
from flask import Flask
import docker

app = Flask(__name__)

# 初始化 Docker 客户端
# 因为容器内挂载了宿主机docker.sock，可以直接从环境变量读取连接
client = docker.from_env()

@app.route('/')
def hello():
    return 'dockergo is running inside Docker!'

@app.route('/docker-info')
def docker_info():
    """验证Docker API是否可用"""
    try:
        info = client.info()
        return {
            "status": "ok",
            "containers_running": info['ContainersRunning'],
            "docker_version": info['ServerVersion']
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
