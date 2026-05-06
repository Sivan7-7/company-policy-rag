# Azure VM 内网-only 部署教程

本文档说明如何把公司政策 RAG 系统部署到 Azure Virtual Machine，并且仅允许公司内部成员通过内网访问。

## 1. 部署目标

目标架构：

```text
员工电脑
  -> 公司 VPN / Azure Point-to-Site VPN / ExpressRoute
  -> Azure VNet 私有网络
  -> Azure VM Private IP
  -> Nginx
  -> FastAPI Docker 服务
  -> Chroma 向量数据库
```

安全原则：

- FastAPI 容器只绑定 `127.0.0.1:8000`
- Nginx 只监听 Azure VM 的私有 IP
- Azure Network Security Group 不允许公网访问 `80`、`443`、`8000`
- 员工必须先进入公司内网或 Azure VNet 后才能访问
- SSH/RDP 管理端口不直接开放给公网，优先使用 Azure Bastion 或 VPN

## 2. Azure VM 网络概念

Azure VM 通常有两个地址：

```text
Private IP: 10.x.x.x
Public IP:  公网地址，可选
```

本教程要使用的是 `Private IP`，例如：

```text
10.0.1.4
```

员工访问地址可以是：

```text
http://10.0.1.4
```

也可以让 IT 在内网 DNS 中配置域名：

```text
policy.company.internal -> 10.0.1.4
```

然后员工访问：

```text
http://policy.company.internal
```

## 3. 创建 Azure VM 时的推荐设置

在 Azure Portal 创建 VM 时建议：

- Image：Ubuntu Server 22.04 LTS 或 24.04 LTS
- Size：至少 2 vCPU / 4GB RAM
- Public inbound ports：选择 `None`
- Networking：放入公司的业务 VNet 和子网
- Public IP：生产内网-only 模式下建议不分配
- OS disk：按政策文件规模选择，建议 64GB 起步

如果已经创建了 VM，也可以后续调整网络安全组和 Public IP。

## 4. 找到 VM 私有 IP

Azure Portal 路径：

```text
Virtual machines
-> 你的 VM
-> Networking
-> Network Interface
-> IP configurations
```

记录 `Private IP address`，例如：

```text
10.0.1.4
```

后面 Nginx 会监听这个地址。

## 5. 限制 Azure NSG 入站规则

进入：

```text
Virtual machines
-> 你的 VM
-> Networking
-> Network settings
-> Network security group
-> Inbound security rules
```

删除或禁用这些危险规则：

```text
Source: Any
Port: 80
Action: Allow

Source: Any
Port: 443
Action: Allow

Source: Any
Port: 8000
Action: Allow

Source: Any
Port: 22 / 3389
Action: Allow
```

推荐只允许公司内网或 VPN 地址段访问 Web 端口。

示例规则：

```text
Source: 10.0.0.0/8
Destination port: 80
Protocol: TCP
Action: Allow
Priority: 200
Name: Allow-Company-Internal-HTTP
```

如果你的公司 VPN 客户端地址段是：

```text
172.16.20.0/24
```

则加：

```text
Source: 172.16.20.0/24
Destination port: 80
Protocol: TCP
Action: Allow
Priority: 210
Name: Allow-VPN-HTTP
```

最后保留默认拒绝规则：

```text
DenyAllInBound
```

## 6. 员工如何进入 Azure 内网

常见方式有三种。

### 方式 A：公司已有 VPN 或 ExpressRoute

让网络团队确认：

- 公司办公网络能路由到 Azure VNet 网段
- 员工 VPN 能访问 Azure VM 私有 IP
- DNS 能解析内部域名到 VM 私有 IP

测试：

```bash
ping 10.0.1.4
curl http://10.0.1.4
```

### 方式 B：Azure Point-to-Site VPN

如果没有公司 VPN，可以配置 Azure VPN Gateway 的 Point-to-Site VPN。

效果：

```text
员工电脑连接 Azure VPN
-> 获得 VPN 客户端地址
-> 可以访问 Azure VNet 内的 10.x 私有 IP
```

配置完成后，员工连接 VPN，再访问：

```text
http://10.0.1.4
```

### 方式 C：临时只允许固定办公室公网 IP

这不是严格内网-only，但可作为过渡。

NSG 入站规则：

```text
Source: 公司办公室公网 IP
Destination port: 80
Action: Allow
```

不要使用：

```text
Source: Any
```

## 7. 上传项目到 Azure VM

如果 VM 没有公网 SSH，推荐通过 Azure Bastion 或 VPN 登录。

进入服务器后：

```bash
sudo mkdir -p /opt/policy-rag
sudo chown -R $USER:$USER /opt/policy-rag
```

上传项目可以使用：

- Git clone
- Azure Bastion 文件传输
- 通过 VPN 后使用 `scp`
- Azure Storage 临时中转

上传后进入目录：

```bash
cd /opt/policy-rag
```

## 8. 安装 Docker 和 Nginx

```bash
sudo apt update
sudo apt install -y docker.io docker-compose-plugin nginx
sudo systemctl enable --now docker nginx
```

验证：

```bash
docker --version
docker compose version
nginx -v
```

## 9. 配置环境变量

复制模板：

```bash
cp .env.example .env
nano .env
```

推荐配置：

```bash
OPENAI_API_KEY=你的_API_KEY
OPENAI_BASE_URL=

APP_NAME=Company Policy RAG
POLICY_DIR=policies
CHROMA_DIR=storage/chroma
MANIFEST_DB=storage/manifest.sqlite3
CHROMA_COLLECTION=company_policies

CHAT_MODEL=gpt-4o-mini
EMBEDDING_MODEL=text-embedding-3-small

CHUNK_SIZE=900
CHUNK_OVERLAP=150
RETRIEVER_K=5
INDEX_SCAN_INTERVAL_SECONDS=30
MAX_UPLOAD_SIZE_MB=25
```

如果使用公司内部模型网关：

```bash
OPENAI_BASE_URL=https://你的内部模型网关/v1
```

## 10. 配置 Docker 仅绑定本机端口

生产内网部署建议不要直接暴露容器端口给外部网络。

将 `docker-compose.yml` 中的端口改为：

```yaml
ports:
  - "127.0.0.1:8000:8000"
```

完整示例：

```yaml
services:
  policy-rag:
    build: .
    ports:
      - "127.0.0.1:8000:8000"
    env_file:
      - .env
    volumes:
      - ./policies:/app/policies
      - ./storage:/app/storage
```

这样只有 VM 本机可以访问 FastAPI：

```text
http://127.0.0.1:8000
```

员工无法直接访问：

```text
http://10.0.1.4:8000
```

## 11. 启动应用

```bash
docker compose up -d --build
```

查看状态：

```bash
docker compose ps
docker compose logs -f
```

在 VM 本机测试：

```bash
curl http://127.0.0.1:8000/api/status
```

如果看到 JSON 返回，说明 FastAPI 正常。

## 12. 配置 Nginx 只监听私有 IP

假设 Azure VM 私有 IP 是：

```text
10.0.1.4
```

创建 Nginx 配置：

```bash
sudo nano /etc/nginx/sites-available/policy-rag-internal
```

写入：

```nginx
server {
    listen 10.0.1.4:80;
    server_name policy.company.internal _;

    client_max_body_size 50M;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

启用：

```bash
sudo ln -s /etc/nginx/sites-available/policy-rag-internal /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

在 VM 本机测试：

```bash
curl http://10.0.1.4/api/status
```

员工连接 VPN 后访问：

```text
http://10.0.1.4
```

或：

```text
http://policy.company.internal
```

## 13. 内网 DNS 配置

如果希望员工不用记 IP，让 IT 配置内部 DNS：

```text
policy.company.internal A 10.0.1.4
```

配置位置取决于公司网络：

- Windows DNS Server
- Azure Private DNS Zone
- 公司防火墙/DNS
- 内部网关 DNS

如果使用 Azure Private DNS Zone：

```text
Zone: company.internal
Record: policy
Type: A
Value: 10.0.1.4
```

确保员工 VPN DNS 能查询这个 Zone。

## 14. 内网 HTTPS 选择

内网-only 可以先用 HTTP，但更推荐 HTTPS。

可选方案：

- 公司内部 CA 签发证书
- Azure Application Gateway Private Frontend + 内部证书
- Nginx 使用内部证书

Nginx HTTPS 示例：

```nginx
server {
    listen 10.0.1.4:443 ssl;
    server_name policy.company.internal;

    ssl_certificate /etc/nginx/certs/policy.company.internal.crt;
    ssl_certificate_key /etc/nginx/certs/policy.company.internal.key;

    client_max_body_size 50M;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto https;
    }
}
```

同时 NSG 允许公司内网或 VPN 网段访问 `443`。

## 15. 管理 VM 的安全方式

不要把 SSH `22` 或 RDP `3389` 对公网开放。

推荐：

- Azure Bastion
- 公司 VPN 后 SSH
- Just-in-time VM access
- 限制 SSH 来源为固定管理网段

如果使用 Azure Bastion，目标 VM 不需要 Public IP。

## 16. 放入政策文件

将政策文件放入：

```text
/opt/policy-rag/policies
```

支持：

```text
.pdf
.docx
.txt
.md
.csv
```

系统会定时扫描并增量更新向量库。

也可以手动同步：

```bash
curl -X POST http://127.0.0.1:8000/api/reindex
```

## 17. 员工访问方式

员工需要先连接公司内网或 VPN，然后访问：

```text
http://10.0.1.4
```

或：

```text
http://policy.company.internal
```

如果访问失败，先检查：

- 员工是否连接 VPN
- 员工电脑是否能访问 `10.0.1.4`
- Azure NSG 是否允许员工 VPN 网段访问 `80` 或 `443`
- Nginx 是否监听 VM 私有 IP
- Docker 是否正常运行

## 18. 上线前安全检查

确认 Azure NSG 没有：

```text
Source: Any
Port: 80 / 443 / 8000 / 22 / 3389
Action: Allow
```

确认 Docker 端口绑定：

```yaml
ports:
  - "127.0.0.1:8000:8000"
```

确认 Nginx 监听私有 IP：

```nginx
listen 10.0.1.4:80;
```

确认从公网不能访问：

```bash
curl http://公网IP
curl http://公网IP:8000
```

这些请求应该失败或超时。

确认从 VPN/内网能访问：

```bash
curl http://10.0.1.4/api/status
```

## 19. 日常维护

查看日志：

```bash
cd /opt/policy-rag
docker compose logs -f
```

重启：

```bash
docker compose restart
```

更新代码：

```bash
docker compose up -d --build
```

查看索引状态：

```bash
curl http://127.0.0.1:8000/api/status
```

## 20. 备份

必须备份：

```text
/opt/policy-rag/policies
/opt/policy-rag/storage
/opt/policy-rag/.env
```

备份命令：

```bash
cd /opt/policy-rag
tar -czf policy-rag-backup-$(date +%F).tar.gz policies storage .env
```

恢复后：

```bash
docker compose up -d
```

## 21. 故障排查

### 员工访问不了

在员工电脑测试：

```bash
ping 10.0.1.4
curl http://10.0.1.4
```

在 VM 上测试：

```bash
curl http://127.0.0.1:8000/api/status
curl http://10.0.1.4/api/status
```

检查 Nginx：

```bash
sudo nginx -t
sudo systemctl status nginx
```

检查容器：

```bash
docker compose ps
docker compose logs -f
```

### VM 本机可访问，员工访问不了

通常是网络问题：

- VPN 没连
- VNet 路由没打通
- NSG 没放行员工 VPN 地址段
- 公司防火墙没有允许到 Azure VNet
- 内网 DNS 没解析到私有 IP

### 员工能打开页面，但提问失败

检查：

```bash
docker compose logs -f
```

重点看：

- `OPENAI_API_KEY`
- `OPENAI_BASE_URL`
- 模型名称
- 服务器是否能访问模型 API

### 新政策文件没有被检索到

确认文件在：

```text
/opt/policy-rag/policies
```

手动同步：

```bash
curl -X POST http://127.0.0.1:8000/api/reindex
```

查看索引数量：

```bash
curl http://127.0.0.1:8000/api/status
```

