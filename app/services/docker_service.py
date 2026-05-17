# ~/dockergo/app/services/docker_service.py
import docker
import uuid

client = docker.from_env()

# ============ 平台级配置 ============
TRAEFIK_NETWORK = "dockergo-net"      # Traefik 所在的 Docker 网络
BASE_DOMAIN = "localhost"             # MVP阶段用 localhost，未来换成你的域名
DEFAULT_MEMORY = "256m"               # 每个用户环境的内存限制
DEFAULT_CPUS = 0.5                    # 每个用户环境的 CPU 限制

def create_user_environment(user_id):
    """
    为一个新用户创建独立的Docker运行环境。
    
    参数:
        user_id (str): 用户的唯一标识
    
    返回:
        dict: 包含容器ID、访问地址、默认密码等信息
    """
    # 1. 为用户生成唯一的资源标识
    instance_slug = f"user{user_id}-{uuid.uuid4().hex[:6]}"
    volume_name = f"data-{instance_slug}"
    network_name = f"net-{instance_slug}"
    container_name = f"env-{instance_slug}"

    # 2. 创建独立数据卷（如果不存在则新建）
    try:
        volume = client.volumes.get(volume_name)
    except docker.errors.NotFound:
        volume = client.volumes.create(volume_name)

    # 3. 创建独立的 Docker 网络
    try:
        network = client.networks.get(network_name)
    except docker.errors.NotFound:
        network = client.networks.create(network_name, driver="bridge")

    # 4. 准备环境变量（默认密码建议强制首次登录修改）
    environment = {
        "DEFAULT_ADMIN_PASS": "changeme123",
        "USER_ID": str(user_id)
    }

    # 5. 启动用户容器
    container = client.containers.run(
        image="dockergo-golden:latest",  # 挂载黄金镜像
        name=container_name,
        detach=True,
        tty=True,  # 保持运行
        stdin_open=True,
        restart_policy={"Name": "unless-stopped"},
        environment=environment,
        #volumes={
        #    volume.name: {"bind": "/workspace", "mode": "rw"}
        #},
        mem_limit=DEFAULT_MEMORY,
        nano_cpus=int(DEFAULT_CPUS * 1e9),
        network=network_name,
        # 安全加固：禁止特权模式，限制能力
        privileged=False,
        cap_drop=["ALL"],
        cap_add=["NET_BIND_SERVICE"],
        labels={
            "dockergo.user_id": str(user_id),
            "dockergo.instance_slug": instance_slug,
            "traefik.enable": "false",  # MVP阶段暂不开启Traefik路由
        }
    )

    # 6. 将容器也接入到 Traefik 网络，以便将来开放对外访问
    try:
        traefik_net = client.networks.get(TRAEFIK_NETWORK)
        traefik_net.connect(container)
    except docker.errors.NotFound:
        print(f"警告：未找到 Traefik 网络 '{TRAEFIK_NETWORK}'，跳过接入")

    # 7. 返回关键信息
    return {
        "container_id": container.id,
        "container_name": container_name,
        "volume_name": volume.name,
        "network_name": network_name,
        "default_password": environment["DEFAULT_ADMIN_PASS"],
        "message": f"环境创建成功！容器名: {container_name}"
    }

def get_user_container(user_id):
    """获取用户最新创建的运行中容器"""
    containers = client.containers.list(
        filters={
            "label": f"dockergo.user_id={user_id}",
            "status": "running"
        }
    )
    if not containers:
        raise ValueError(f"未找到用户 {user_id} 的运行中环境，请先创建环境")
    
    # 按创建时间降序排列，取最新的那个
    containers.sort(key=lambda c: c.attrs['Created'], reverse=True)
    return containers[0]


def commit_user_environment(user_id, image_name="hot-image", tag="latest"):
    """
    将用户当前运行的环境（容器）保存为新的 Docker 镜像。

    参数:
        user_id (str): 用户ID
        image_name (str): 镜像名称，默认 "hot-image"
        tag (str): 镜像标签，默认 "latest"

    返回:
        dict: 包含新镜像的完整名称和ID
    """
    container = get_user_container(user_id)

    # 拼接完整的镜像标签
    repository = f"user-{user_id}-{image_name}"
    full_tag = f"{repository}:{tag}"

    # 执行 docker commit
    image = client.api.commit(
        container.id,
        repository=repository,
        tag=tag
    )
    # docker SDK 的 commit 返回镜像 ID (字典格式)
    image_id = image.get('Id', '')

    # 获取镜像对象以确认
    new_image = client.images.get(full_tag)
    return {
        "status": "success",
        "image_id": image_id[:12],  # 短ID
        "image_name": full_tag,
        "size": new_image.attrs.get('Size', 0)
    }
import uuid
from datetime import datetime

# 内存中的分享存储（服务重启后会丢失，后续可替换为数据库）
_share_store = {}

def create_share(image_name, user_id):
    """
    为一个已存在的热镜像生成私密分享码。
    
    参数:
        image_name (str): 完整镜像名，如 "user-1-my-first-image:v2"
        user_id (str): 分享者的用户ID
    
    返回:
        dict: 包含 share_code 和完整的分享链接
    """
    # 1. 校验镜像是否存在
    try:
        client.images.get(image_name)
    except docker.errors.ImageNotFound:
        raise ValueError(f"镜像 {image_name} 不存在，请先生成热镜像")

    # 2. 生成唯一分享码
    share_code = uuid.uuid4().hex[:12]
    
    # 3. 存储分享信息
    _share_store[share_code] = {
        "image_name": image_name,
        "owner_id": str(user_id),
        "created_at": datetime.utcnow().isoformat(),
        "used": False
    }
    
    return {
        "share_code": share_code,
        "image_name": image_name,
        "message": "分享已创建，将 share_code 发送给接收方即可"
    }

def deploy_from_share(share_code, new_user_id):
    """
    通过分享码为新用户部署一个热镜像环境。
    
    参数:
        share_code (str): 分享码
        new_user_id (str): 接收方用户ID
    
    返回:
        dict: 新容器的信息
    """
    # 1. 校验分享码
    if share_code not in _share_store:
        raise ValueError("无效的分享码")
    
    share_info = _share_store[share_code]
    
    # 2. 获取镜像并创建新容器
    image_name = share_info["image_name"]
    try:
        client.images.get(image_name)
    except docker.errors.ImageNotFound:
        raise ValueError(f"镜像 {image_name} 不存在，可能已被删除")

    # 3. 使用已有的 create_user_environment 逻辑，但改用指定的镜像
    # 为了不破坏原有结构，我们直接在内部调用，并传入自定义镜像
    instance_slug = f"share-{share_code}-user{new_user_id}"
    container_name = f"env-share-{instance_slug}"
    
    # 创建独立网络
    network_name = f"net-{instance_slug}"
    try:
        network = client.networks.get(network_name)
    except docker.errors.NotFound:
        network = client.networks.create(network_name, driver="bridge")
    
    # 准备环境变量
    environment = {
        "DEFAULT_ADMIN_PASS": "changeme123",
        "USER_ID": str(new_user_id),
        "SHARE_CODE": share_code
    }
    
    # 启动容器
    container = client.containers.run(
        image=image_name,
        name=container_name,
        detach=True,
        tty=True,
        stdin_open=True,
        restart_policy={"Name": "unless-stopped"},
        environment=environment,
        mem_limit="256m",
        nano_cpus=int(0.5 * 1e9),
        network=network_name,
        privileged=False,
        cap_drop=["ALL"],
        cap_add=["NET_BIND_SERVICE"],
        labels={
            "dockergo.user_id": str(new_user_id),
            "dockergo.share_code": share_code,
            "dockergo.instance_slug": instance_slug
        }
    )
    
    # 尝试接入主网络
    try:
        traefik_net = client.networks.get("dockergo-net")
        traefik_net.connect(container)
    except:
        pass
    
    # 标记分享已使用（可选）
    share_info["used"] = True
    
    return {
        "container_id": container.id,
        "container_name": container_name,
        "image_name": image_name,
        "message": f"分享环境已就绪！容器名: {container_name}"
    }
