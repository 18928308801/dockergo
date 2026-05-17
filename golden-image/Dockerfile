# ~/dockergo/golden-image/Dockerfile
# dockergo 黄金基础镜像，为每个用户提供开箱即用的开发环境

FROM ubuntu:22.04

# 设置非交互式安装，避免时区等配置卡住
ENV DEBIAN_FRONTEND=noninteractive

# 1. 更新系统并安装基础工具（包括 Buildah）
RUN apt-get update && apt-get install -y \
    git \
    curl \
    wget \
    vim \
    nano \
    python3 \
    python3-pip \
    ca-certificates \
    tzdata \
    buildah \
    sudo \
    && rm -rf /var/lib/apt/lists/*

# 2. 创建普通用户 dev，并赋予必要权限（允许无密码使用 buildah）
RUN useradd -m -s /bin/bash dev && \
    echo "dev ALL=(ALL) NOPASSWD:ALL" >> /etc/sudoers

# 3. 设置工作目录
WORKDIR /workspace
RUN chown dev:dev /workspace

# 4. 还原环境变量
ENV DEBIAN_FRONTEND=dialog

# 5. 默认切换到 dev 用户
USER dev

# 为 dev 用户配置 buildah rootless 并添加别名
RUN echo "alias docker=buildah" >> /home/dev/.bashrc && \
    mkdir -p /home/dev/.config/containers && \
    printf "[storage]\ndriver = \"vfs\"\n" > /home/dev/.config/containers/storage.conf

# 6. 设置一些友好的环境变量
ENV LANG=C.UTF-8 \
    LC_ALL=C.UTF-8

CMD ["/bin/bash"]
