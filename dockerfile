FROM python:3.11-slim

WORKDIR /app

# 安装依赖
COPY requirements.txt .
RUN pip install -r requirements.txt -i https://mirrors.aliyun.com/pypi/simple/ --trusted-host mirrors.aliyun.com

# 复制整个 app 目录到容器内的 /app 目录
COPY app/ .

# 暴露端口
EXPOSE 5000

# 使用 Flask 命令行启动，替代原来的 'python app.py'
CMD ["flask", "run", "--host=0.0.0.0", "--port=5000"]
