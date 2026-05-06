# 公司政策 RAG 系统服务器部署教程

本文档说明如何把 FastAPI + LangChain RAG 系统部署到 Linux 服务器，并通过域名和 HTTPS 提供给公司员工访问。

## 1. 服务器要求

推荐配置：

- Ubuntu 22.04 或 Ubuntu 24.04
- 2 核 CPU、4GB 内存起步
- 50GB 以上磁盘空间
- 可访问 OpenAI API 或公司内部 OpenAI-compatible API
- 已准备域名，例如 `policy.yourcompany.com`

如果只在公司内网使用，可以不配置公网域名，但仍建议使用 Nginx 反向代理。

## 2. 安装基础环境

登录服务器：

```bash
ssh user@你的服务器IP
```

安装 Docker、Docker Compose、Nginx 和 Certbot：

```bash
sudo apt update
sudo apt install -y docker.io docker-compose-plugin nginx certbot python3-certbot-nginx
sudo systemctl enable --now docker nginx
```

确认 Docker 可用：

```bash
docker --version
docker compose version
```

## 3. 上传项目

方式一：从本地上传：

```bash
scp -r /Users/xy/Documents/Codex/2026-05-05/langchain-rag-fastapi-ai user@你的服务器IP:/opt/policy-rag
```

方式二：如果你已经放到 Git 仓库：

```bash
cd /opt
git clone 你的仓库地址 policy-rag
```

进入项目目录：

```bash
cd /opt/policy-rag
```

## 4. 配置环境变量

复制环境变量模板：

```bash
cp .env.example .env
nano .env
```

推荐生产配置：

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

如果使用公司内部兼容 OpenAI 的 API，填写：

```bash
OPENAI_BASE_URL=https://你的内部模型网关/v1
```

## 5. 准备政策文件目录

把公司政策文件放到：

```text
/opt/policy-rag/policies
```

支持文件格式：

- `.pdf`
- `.docx`
- `.txt`
- `.md`
- `.csv`

示例：

```bash
cp /tmp/员工手册.pdf /opt/policy-rag/policies/
cp /tmp/报销制度.docx /opt/policy-rag/policies/
```

系统启动后会自动扫描该目录，并在文件新增、修改、删除时动态更新向量数据库。

## 6. 启动应用

构建并后台启动：

```bash
docker compose up -d --build
```

查看容器状态：

```bash
docker compose ps
```

查看日志：

```bash
docker compose logs -f
```

如果日志中看到应用启动成功，先用服务器 IP 测试：

```bash
curl http://127.0.0.1:8000/api/status
```

返回类似：

```json
{
  "indexed_files": 3,
  "vector_count": 128,
  "policy_dir": "policies",
  "collection": "company_policies_openai"
}
```

## 7. 配置 Nginx 反向代理

假设域名是：

```text
policy.yourcompany.com
```

创建配置：

```bash
sudo nano /etc/nginx/sites-available/policy-rag
```

写入：

```nginx
server {
    listen 80;
    server_name policy.yourcompany.com;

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

启用配置：

```bash
sudo ln -s /etc/nginx/sites-available/policy-rag /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

浏览器访问：

```text
http://policy.yourcompany.com
```

## 8. 配置 HTTPS

域名解析到服务器后，执行：

```bash
sudo certbot --nginx -d policy.yourcompany.com
```

成功后访问：

```text
https://policy.yourcompany.com
```

Certbot 会自动配置证书续期。

## 9. 给员工开放访问

员工可以通过网页端使用：

```text
https://policy.yourcompany.com
```

网页端支持：

- 上传政策文件
- 同步索引
- 提问政策问题
- 查看 AI 回答引用来源

正式上线前建议加访问控制。

## 10. 访问控制建议

最低安全方案：

- 只允许公司 VPN 或内网访问
- 不直接暴露公网

更完整方案：

- Nginx Basic Auth
- 公司 SSO
- OAuth2 Proxy
- Cloudflare Access
- Azure AD / Google Workspace 登录

如果临时使用 Basic Auth：

```bash
sudo apt install -y apache2-utils
sudo htpasswd -c /etc/nginx/.policy-rag.htpasswd admin
```

在 Nginx `location /` 中增加：

```nginx
auth_basic "Company Policy RAG";
auth_basic_user_file /etc/nginx/.policy-rag.htpasswd;
```

然后重新加载：

```bash
sudo nginx -t
sudo systemctl reload nginx
```

## 11. 日常维护

查看日志：

```bash
cd /opt/policy-rag
docker compose logs -f
```

重启服务：

```bash
docker compose restart
```

更新代码后重新构建：

```bash
docker compose up -d --build
```

手动触发索引同步：

```bash
curl -X POST http://127.0.0.1:8000/api/reindex
```

查看索引状态：

```bash
curl http://127.0.0.1:8000/api/status
```

## 12. 备份

必须备份：

```text
/opt/policy-rag/policies
/opt/policy-rag/storage
/opt/policy-rag/.env
```

示例备份命令：

```bash
tar -czf policy-rag-backup-$(date +%F).tar.gz policies storage .env
```

恢复时把这三个内容放回项目目录，然后重启：

```bash
docker compose restart
```

## 13. 常见问题

### 页面打不开

检查容器：

```bash
docker compose ps
docker compose logs -f
```

检查 Nginx：

```bash
sudo nginx -t
sudo systemctl status nginx
```

### AI 回答失败

检查 `.env`：

```bash
OPENAI_API_KEY=是否填写
OPENAI_BASE_URL=是否正确
CHAT_MODEL=模型是否可用
EMBEDDING_MODEL=模型是否可用
```

检查日志：

```bash
docker compose logs -f
```

### 新文件没有被索引

确认文件放在：

```text
/opt/policy-rag/policies
```

确认格式是支持的 `.pdf`、`.docx`、`.txt`、`.md`、`.csv`。

也可以手动触发：

```bash
curl -X POST http://127.0.0.1:8000/api/reindex
```

### 端口冲突

如果服务器已有服务占用 8000，可以修改 `docker-compose.yml`：

```yaml
ports:
  - "8010:8000"
```

同时修改 Nginx：

```nginx
proxy_pass http://127.0.0.1:8010;
```

## 14. 上线检查清单

- `.env` 已配置真实 API Key
- 政策文件已放入 `policies/`
- `docker compose ps` 显示服务正常
- `/api/status` 能看到文件和向量数量
- 域名能访问
- HTTPS 已启用
- 已限制访问范围或配置登录认证
- 已设置备份策略

