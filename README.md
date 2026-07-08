# HALO Bridge

Halliday 眼镜桥接方案 — 让 Halliday AI 眼镜使用国产翻译 API 和国产大模型。

## 架构

```
┌─────────────────┐     ┌──────────────┐     ┌──────────────────┐
│  Halliday 眼镜   │ ──▶ │  HALO Bridge  │ ──▶ │  百度翻译 API      │
│  (手机 App)      │     │  (本服务)      │     │  腾讯云 TMT        │
└─────────────────┘     │              │     │  阿里云 MT         │
                        │              │     │                  │
                        │  翻译适配器    │     │  DeepSeek API     │
                        │  LLM 适配器    │ ──▶ │  智谱 GLM-4       │
                        │  会话管理      │     │  通义千问          │
                        └──────────────┘     └──────────────────┘
```

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置 API 密钥

```bash
# 复制环境变量模板
cp .env.example .env

# 编辑 .env，填入你的 API 密钥
```

或者直接编辑 `config.yaml` 填入密钥（不推荐，建议用 .env）。

### 3. 启动服务

```bash
python run.py
```

默认监听 `http://0.0.0.0:8100`。

```bash
# 自定义端口
python run.py -p 9000

# 调试模式
python run.py --debug
```

### 4. 验证服务

```bash
# 健康检查
curl http://localhost:8100/api/halo/health

# 查看已启用的引擎
curl http://localhost:8100/api/halo/engines

# 测试翻译
curl -X POST http://localhost:8100/api/halo/translate \
  -H "Content-Type: application/json" \
  -d '{"text":"Hello world","source_lang":"en","target_lang":"zh"}'

# 测试对话
curl -X POST http://localhost:8100/api/halo/chat \
  -H "Content-Type: application/json" \
  -d '{"message":"今天天气怎么样？"}'
```

## API 文档

服务启动后访问 `http://localhost:8100/docs` 查看 Swagger 文档。

### POST /api/halo/translate

| 参数 | 类型 | 说明 |
|------|------|------|
| text | string | 待翻译文本（必填） |
| source_lang | string | 源语言，默认 `auto` |
| target_lang | string | 目标语言，默认 `zh` |
| adapter | string | 翻译引擎：`baidu` / `tencent` / `alicloud` |

### POST /api/halo/chat

| 参数 | 类型 | 说明 |
|------|------|------|
| message | string | 用户消息（必填） |
| session_id | string | 会话 ID，不填则自动创建 |
| adapter | string | LLM 引擎：`deepseek` / `zhipu` / `qwen` |
| system_prompt | string | 覆盖系统提示词 |
| max_tokens | int | 最大输出 token，默认 512 |
| temperature | float | 温度参数，默认 0.7 |

### POST /api/halo/session

管理会话历史。

```json
{"session_id": "xxx", "action": "get" | "clear" | "delete"}
```

## 对接 Halliday 眼镜

HALO Bridge 设计为与 Halliday 手机 App 配合使用。有两种对接方式：

### 方式 A：DNS / Hosts 劫持（推荐）

1. 将手机与电脑连到同一局域网
2. 在手机上修改 hosts 文件（需 root）或配置 DNS，将 Halliday API 域名指向桥接服务 IP
3. 桥接服务接收眼镜请求后，转发到国产 API

### 方式 B：App 代理设置

如果 Halliday App 支持自定义 API 地址，直接将 API endpoint 设置为 `http://<桥接服务IP>:8100`。

## 支持的引擎

### 翻译

| 引擎 | 说明 | 获取密钥 |
|------|------|----------|
| 百度翻译 | 通用翻译 API，免费额度 100 万字符/月 | https://fanyi-api.baidu.com |
| 腾讯云 TMT | 机器翻译，每月 500 万字符免费 | https://cloud.tencent.com/product/tmt |
| 阿里云 MT | 机器翻译，通用版 | https://www.aliyun.com/product/ai/base_alimt |

### 大模型

| 引擎 | 说明 | 获取密钥 |
|------|------|----------|
| DeepSeek | 国产最强开源模型，极低成本 | https://platform.deepseek.com |
| 智谱 GLM-4 | 清华系，Flash 版免费 | https://open.bigmodel.cn |
| 通义千问 | 阿里系，Turbo 版免费额度 | https://dashscope.aliyun.com |

## 安全建议

1. 生产环境务必设置 `BRIDGE_API_KEY`，并在请求中携带 `Authorization: Bearer <key>`
2. 密钥放在 `.env` 中，不要提交到 Git
3. 建议配合 Nginx 反向代理，加上 HTTPS 和限流

## 项目结构

```
halo-bridge/
├── run.py                          # 启动入口
├── config.yaml                     # 主配置文件
├── .env.example                    # 环境变量模板
├── requirements.txt
├── server/
│   ├── app.py                      # FastAPI 应用工厂
│   └── routes.py                   # API 路由
├── bridge/
│   ├── session.py                  # 会话管理
│   └── adapters/
│       ├── translation/            # 翻译适配器
│       │   ├── base.py             #   抽象基类
│       │   ├── baidu.py            #   百度翻译
│       │   ├── tencent.py          #   腾讯云 TMT
│       │   ├── alicloud.py         #   阿里云 MT
│       │   └── registry.py         #   注册中心
│       └── llm/                    # LLM 适配器
│           ├── base.py             #   抽象基类
│           ├── openai_compat.py    #   OpenAI 兼容层
│           ├── deepseek.py         #   DeepSeek
│           ├── zhipu.py            #   智谱 GLM
│           ├── qwen.py             #   通义千问
│           └── registry.py         #   注册中心
└── README.md
```
