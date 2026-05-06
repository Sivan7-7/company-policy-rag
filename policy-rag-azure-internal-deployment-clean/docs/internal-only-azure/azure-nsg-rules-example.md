# Azure NSG 规则示例

以下规则是示例，请把网段替换成你的公司内网或 VPN 地址段。

## 允许公司 VPN 访问 HTTP

```text
Name: Allow-VPN-HTTP
Priority: 200
Source: 172.16.20.0/24
Source port ranges: *
Destination: Any
Destination port ranges: 80
Protocol: TCP
Action: Allow
```

## 允许公司 VPN 访问 HTTPS

```text
Name: Allow-VPN-HTTPS
Priority: 210
Source: 172.16.20.0/24
Source port ranges: *
Destination: Any
Destination port ranges: 443
Protocol: TCP
Action: Allow
```

## 禁止 FastAPI 端口公网访问

不要创建以下规则：

```text
Source: Any
Destination port ranges: 8000
Action: Allow
```

FastAPI 应只绑定 VM 本机：

```yaml
ports:
  - "127.0.0.1:8000:8000"
```

## SSH 管理建议

不要创建：

```text
Source: Any
Destination port ranges: 22
Action: Allow
```

推荐使用：

- Azure Bastion
- VPN 后 SSH
- 限制来源为固定管理网段
- Just-in-time VM access

