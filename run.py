"""HALO Bridge 启动入口"""

import argparse
import logging
import os
import sys
from pathlib import Path

import yaml
from dotenv import load_dotenv


def main():
    parser = argparse.ArgumentParser(description="HALO Bridge — Halliday 眼镜桥接服务")
    parser.add_argument("-c", "--config", default="config.yaml", help="配置文件路径")
    parser.add_argument("-p", "--port", type=int, help="服务端口（覆盖配置文件）")
    parser.add_argument("--host", default=None, help="监听地址（覆盖配置文件）")
    parser.add_argument("--debug", action="store_true", help="调试模式")
    args = parser.parse_args()

    # 加载 .env
    env_path = Path(args.config).parent / ".env"
    if env_path.exists():
        load_dotenv(env_path)
    else:
        load_dotenv()

    # 加载配置
    config_path = Path(args.config)
    if not config_path.exists():
        print(f"错误: 配置文件不存在: {config_path}")
        sys.exit(1)

    with open(config_path, "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)

    # 用环境变量覆盖配置中的密钥（.env 优先级高于配置文件明文）
    _apply_env_overrides(config)

    # 命令行参数覆盖
    if args.port:
        config.setdefault("server", {})["port"] = args.port
    if args.host:
        config.setdefault("server", {})["host"] = args.host
    if args.debug:
        config.setdefault("server", {})["debug"] = True

    # 日志
    log_level = logging.DEBUG if config.get("server", {}).get("debug") else logging.INFO
    logging.basicConfig(
        level=log_level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # 创建应用
    from server.app import create_app
    app = create_app(config)

    # 启动
    host = config["server"].get("host", "0.0.0.0")
    port = config["server"].get("port", 8100)
    debug = config["server"].get("debug", False)

    import uvicorn
    uvicorn.run(app, host=host, port=port, log_level="info" if not debug else "debug")


def _apply_env_overrides(config: dict):
    """用环境变量覆盖配置中的密钥字段"""
    mapping = {
        ("translation", "baidu", "appid"): "BAIDU_APPID",
        ("translation", "baidu", "secret_key"): "BAIDU_SECRET_KEY",
        ("translation", "tencent", "secret_id"): "TENCENT_SECRET_ID",
        ("translation", "tencent", "secret_key"): "TENCENT_SECRET_KEY",
        ("translation", "alicloud", "access_key_id"): "ALICLOUD_ACCESS_KEY_ID",
        ("translation", "alicloud", "access_key_secret"): "ALICLOUD_ACCESS_KEY_SECRET",
        ("llm", "deepseek", "api_key"): "DEEPSEEK_API_KEY",
        ("llm", "zhipu", "api_key"): "ZHIPU_API_KEY",
        ("llm", "qwen", "api_key"): "QWEN_API_KEY",
        ("server", "api_key"): "BRIDGE_API_KEY",
    }
    for keys, env_var in mapping.items():
        val = os.getenv(env_var, "")
        if val:
            d = config
            for k in keys[:-1]:
                d = d.setdefault(k, {})
            d[keys[-1]] = val


if __name__ == "__main__":
    main()
