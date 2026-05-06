# Azure VM 内网部署检查清单

## Azure 网络

- VM 位于公司业务 VNet
- 已记录 VM Private IP，例如 `10.0.1.4`
- 员工电脑能通过 VPN、公司内网或 ExpressRoute 访问该 VNet
- 不依赖 VM Public IP 提供业务访问

## NSG 入站规则

不得存在：

```text
Source: Any
Port: 80 / 443 / 8000 / 22 / 3389
Action: Allow
```

推荐存在：

```text
Source: 公司内网网段或 VPN 客户端网段
Port: 80 或 443
Action: Allow
```

## Docker

`docker-compose.yml` 端口必须是：

```yaml
ports:
  - "127.0.0.1:8000:8000"
```

检查：

```bash
docker compose ps
curl http://127.0.0.1:8000/api/status
```

## Nginx

Nginx 监听 VM 私有 IP：

```nginx
listen 10.0.1.4:80;
```

或 HTTPS：

```nginx
listen 10.0.1.4:443 ssl;
```

检查：

```bash
sudo nginx -t
sudo systemctl reload nginx
curl http://10.0.1.4/api/status
```

## 内网 DNS

可选但推荐：

```text
policy.company.internal -> 10.0.1.4
```

员工连接 VPN 后测试：

```bash
nslookup policy.company.internal
curl http://policy.company.internal
```

## 业务配置

- `.env` 已填写模型 API Key
- `policies/` 已放入政策文件
- `storage/` 已持久化挂载
- `/api/status` 显示文件数和向量数正常

## 上线验证

从公网测试应失败：

```bash
curl http://公网IP
curl http://公网IP:8000
```

从 VPN/内网测试应成功：

```bash
curl http://10.0.1.4/api/status
```

## 备份

必须备份：

```text
policies/
storage/
.env
```

