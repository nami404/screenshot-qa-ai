# config.py
"""配置文件加载器 - 从 config.yaml 读取所有配置"""
import os
import yaml

_CONFIG_PATH = os.path.join(os.path.dirname(__file__), "config.yaml")
_TEMPLATE_PATH = os.path.join(os.path.dirname(__file__), "config_template.yaml")

_defaults = {
    "api": {"key": "your-api-key-here", "base_url": "", "model": ""},
    "screenshot": {"region": None, "interval": 1},
    "question": {"next_delay": 1},
    "retry": {
        "max_retries": 2, "base_delay": 1.0, "max_delay": 30.0,
        "screenshot_retries": 2, "click_retries": 2,
    },
    "prompt": "",
}


def _load():
    if os.path.exists(_CONFIG_PATH):
        with open(_CONFIG_PATH, "r", encoding="utf-8") as f:
            return yaml.safe_load(f) or {}
    elif os.path.exists(_TEMPLATE_PATH):
        print(f"[提示] 未找到 config.yaml，请复制 config_template.yaml 为 config.yaml 并填写配置")
        with open(_TEMPLATE_PATH, "r", encoding="utf-8") as f:
            return yaml.safe_load(f) or {}
    return {}


def _get(cfg, path, default):
    """从嵌套字典中安全取值"""
    d = cfg
    for key in path.split("."):
        if isinstance(d, dict):
            d = d.get(key, {})
        else:
            return default
    return d if d != {} else default


_cfg = _load()

# ── API 配置 ──
API_KEY      = _get(_cfg, "api.key", _defaults["api"]["key"])
API_BASE_URL = _get(_cfg, "api.base_url", _defaults["api"]["base_url"])
API_MODEL    = _get(_cfg, "api.model", _defaults["api"]["model"])

# ── 截图配置 ──
SCREENSHOT_REGION = _get(_cfg, "screenshot.region", _defaults["screenshot"]["region"])
CAPTURE_INTERVAL  = _get(_cfg, "screenshot.interval", _defaults["screenshot"]["interval"])

# ── 答题配置 ──
NEXT_QUESTION_DELAY = _get(_cfg, "question.next_delay", _defaults["question"]["next_delay"])

# ── 重试配置 ──
MAX_RETRIES       = _get(_cfg, "retry.max_retries", _defaults["retry"]["max_retries"])
RETRY_BASE_DELAY  = _get(_cfg, "retry.base_delay", _defaults["retry"]["base_delay"])
RETRY_MAX_DELAY   = _get(_cfg, "retry.max_delay", _defaults["retry"]["max_delay"])
SCREENSHOT_RETRIES = _get(_cfg, "retry.screenshot_retries", _defaults["retry"]["screenshot_retries"])
CLICK_RETRIES     = _get(_cfg, "retry.click_retries", _defaults["retry"]["click_retries"])

# ── 提示词（兼容旧代码 IMAGE_QA 变量名） ──
IMAGE_QA = _get(_cfg, "prompt", _defaults["prompt"])