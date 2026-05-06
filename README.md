# 公司政策 RAG 系统

这是一个可运行的 FastAPI + LangChain RAG 项目，用于把公司的政策文件转成向量数据库，并在文件变化后自动增量更新。员工可以通过网页端提问，AI 会基于政策文档检索并回答。

## 功能

- 支持 `.pdf`、`.docx`、`.txt`、`.md`、`.csv` 文件
- 使用 Chroma 持久化向量数据库
- 自动检测政策文件新增、修改、删除并同步向量库
- FastAPI 提供网页端和 REST API
- 回答包含引用来源，便于员工核对政策原文
- 支持 OpenAI 模型，也支持自定义 OpenAI-compatible API

## 项目结构

```text
.
├── app/
│   ├── main.py              # FastAPI 入口
│   ├── config.py            # 环境变量配置
│   ├── rag.py               # RAG 问答链
│   ├── indexer.py           # 文档索引和增量更新
│   ├── loaders.py           # 文档加载器
│   ├── manifest.py          # 文件哈希清单
│   ├── schemas.py           # API schema
│   └── static/
│       ├── index.html
│       ├── styles.css
│       └── app.js
├── policies/                # 放公司政策文件
├── storage/
│   ├── chroma/              # Chroma 向量库
│   └── manifest.sqlite3     # 文件索引清单
├── tests/
├── .env.example
├── requirements.txt
├── Dockerfile
└── docker-compose.yml
```

## 本地运行

1. 创建虚拟环境并安装依赖，建议使用 Python 3.11 或 3.12：

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

2. 配置环境变量：

```bash
cp .env.example .env
```

编辑 `.env`，填入：

```bash
OPENAI_API_KEY=你的_API_KEY
```

如果暂时不填 `OPENAI_API_KEY`，项目也能启动，并使用本地哈希向量进入演示模式；此时回答是“检索片段式回答”，不是大模型生成。配置 API key 后会自动使用 OpenAI Embeddings 和 Chat 模型。

3. 把政策文件放入 `policies/` 目录。

4. 启动服务：

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

5. 打开网页：

[http://localhost:8000](http://localhost:8000)

首次启动会自动扫描 `policies/` 并建立索引。之后每隔 `INDEX_SCAN_INTERVAL_SECONDS` 秒自动检测文件变化。

## Docker 运行

```bash
cp .env.example .env
docker compose up --build
```

访问 [http://localhost:8000](http://localhost:8000)。

## API

### 提问

```bash
curl -X POST http://localhost:8000/api/ask \
  -H "Content-Type: application/json" \
  -d '{"question":"公司的年假政策是什么？"}'
```

### 手动重建或增量同步

```bash
curl -X POST http://localhost:8000/api/reindex
```

### 查看状态

```bash
curl http://localhost:8000/api/status
```

## 生产部署建议

- 将 `policies/` 挂载到公司共享文件目录或对象存储同步目录
- 给 FastAPI 增加公司 SSO、OAuth2 或反向代理认证
- 根据部门权限在 metadata 中加入访问控制字段
- 定期备份 `storage/` 目录
- 如果文档量很大，可把 Chroma 换成 Milvus、Qdrant、Weaviate 或 pgvector
