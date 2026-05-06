# 快速部署清单

## 服务器

- Ubuntu 22.04/24.04
- 已安装 Docker、Docker Compose、Nginx
- 域名已解析到服务器

## 部署命令

```bash
sudo apt update
sudo apt install -y docker.io docker-compose-plugin nginx certbot python3-certbot-nginx
sudo systemctl enable --now docker nginx
cd /opt/policy-rag
cp .env.example .env
nano .env
docker compose up -d --build
docker compose ps
curl http://127.0.0.1:8000/api/status
```

## Nginx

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

## HTTPS

```bash
sudo certbot --nginx -d policy.yourcompany.com
```

## 必备备份

```text
policies/
storage/
.env
```

