"""Netlify Functions handler — 用 Mangum 把 FastAPI 包装成 AWS Lambda 兼容格式

Netlify 会把请求转发到这个 Python function，Mangum 再将它们转给 FastAPI。
"""

import sys
from pathlib import Path

# 确保项目根目录在 sys.path 中（Netlify 函数运行时需要）
ROOT = Path(__file__).resolve().parent.parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import yaml
from mangum import Mangum

from server.app import create_app

# 加载配置
config_path = ROOT / "config.yaml"
if config_path.exists():
    with open(config_path, "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)
else:
    config = {}

# 构建 FastAPI 应用
app = create_app(config)

# Mangum 包装器 — Netlify Functions 入口
handler = Mangum(app, lifespan="off")
