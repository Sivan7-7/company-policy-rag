# Azure VM 公司内网部署教程包

本目录是一套专门用于“公司内部成员通过内网访问”的部署教程。

适用目标：

- RAG 系统部署在 Azure Virtual Machine 上
- 员工必须通过公司内网、Azure VPN、公司 VPN 或 ExpressRoute 才能访问
- 不把 FastAPI、Nginx 或管理端口直接暴露给公网

建议阅读顺序：

1. `azure-vm-internal-deployment-guide.md`：完整部署教程
2. `internal-deploy-checklist.md`：上线前检查清单
3. `nginx-internal-only.conf`：Nginx 内网监听示例
4. `docker-compose.internal.yml`：Docker 仅本机绑定端口示例
5. `server-env.internal.example`：服务器环境变量示例

