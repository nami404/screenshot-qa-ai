# Screenshot QA AI

> 截图 AI 自动问答助手 — 框选题目区域，AI 自动识别答案和选项位置，自动点击答题。

## 控制台输出截图
![Snipaste_2026-06-01_22-57-21.png](Snipaste_2026-06-01_22-57-21.png)

## 原理

```
┌─────────────────────────────────────────────────────────────┐
│  框选题目区域（含题目 + ABCD 选项）                            │
│       ↓                                                     │
│  截图 → 发送给 AI（视觉大模型）                                │
│       ↓                                                     │
│  AI 一次性返回：                                             │
│    ① 答案：B                ← 哪一项正确                      │
│    ② 位置：30%,45%          ← B 选项在截图中的百分比坐标       │
│       ↓                                                     │
│  百分比坐标 → 屏幕绝对坐标 → pyautogui 自动点击                │
│       ↓                                                     │
│  等待页面自动跳转下一题 → 循环                                 │
└─────────────────────────────────────────────────────────────┘
```

## 项目结构

```
screenshot-qa-ai/
├── config.py              # 配置加载器（从 config.yaml 读取）
├── config_template.yaml   # 配置模板（复制为 config.yaml 后填写）
├── main.py                # 入口文件
├── requirements.txt       # Python 依赖
├── .gitignore             # Git 忽略规则
├── model/
│   └── ai.py              # AI 模型调用 + 答案/位置解析 + 自动点击
└── utils/
    ├── image_utils.py        # 截图、base64 编码、点击重试
    └── region_selector.py    # 全屏框选工具（拖拽 + 四边八角调整）
```

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置 API

```bash
# 复制配置模板
copy config_template.yaml config.yaml

# 编辑 config.yaml，填写你的 API 信息
```

```yaml
api:
  key: "sk-xxxxxxxx"                                       # 你的 API 密钥
  base_url: "https://api.openai.com/v1/chat/completions"   # API 地址
  model: "gpt-4o"                                          # 必须使用视觉模型（VL）
```

> ⚠ **模型必须支持视觉（图片输入）**。常见视觉模型：`gpt-4o`、`qwen-vl-max-latest`、`claude-3-opus`、`gemini-pro-vision` 等。

### 3. 运行

```bash
python main.py
```

程序启动后：
1. **全屏框选窗口弹出** — 拖拽鼠标框选题目区域（包含题目和 ABCD 四个选项）
2. 按 `Enter` 确认
3. 输入 `y` 开始自动答题
4. **程序自动循环**：截图 → AI 分析 → 自动点击答案

### 4. 停止

按 `Ctrl + C` 终止程序。

## 配置说明

| 配置项 | 说明 | 默认值 |
|---|---|---|
| `api.key` | API 密钥 | — |
| `api.base_url` | API 接口地址（OpenAI 兼容格式） | — |
| `api.model` | 模型名称（必须是视觉模型） | `qwen-vl-max-latest` |
| `screenshot.interval` | 截图轮询间隔（秒） | `1` |
| `screenshot.region` | 固定截图区域 `[x, y, w, h]`，设为 `null` 每次手动框选 | `null` |
| `question.next_delay` | 点完答案后等待跳转的时间（秒） | `1` |
| `retry.max_retries` | API 调用最大重试次数 | `2` |
| `retry.base_delay` | 重试基础延迟（指数递增） | `1.0` |
| `retry.max_delay` | 重试最大延迟（秒） | `30.0` |
| `retry.screenshot_retries` | 截图失败重试次数 | `2` |
| `retry.click_retries` | 点击失败重试次数 | `2` |

## 框选操作指南

框选窗口支持以下操作：

| 操作 | 方式 |
|---|---|
| **拖选区域** | 鼠标拖拽画矩形 |
| **移动选区** | 拖拽选区内部 |
| **四边调整** | 拖拽上/下/左/右边框中间手柄 |
| **四角调整** | 拖拽四角手柄 |
| **微调位置** | 方向键（1px）/ Ctrl+方向键（10px） |
| **确认** | `Enter` |
| **取消** | `Esc` |

> 选区外半透明遮罩，选区内清晰可见，绿色边框 + 拖拽手柄 + 实时尺寸和坐标显示。

## 容错机制

| 层面 | 措施 |
|---|---|
| **API 调用** | 指数退避重试（最多 N 次） |
| **截图** | 失败自动重试 |
| **点击** | 失败自动重试 |
| **连续失败** | 超过 5 次连续失败进入暂停模式，等 30 秒自动恢复 |
| **答案解析** | 多级正则匹配 + 位置估算回退 |

## AI 返回格式

程序内置提示词要求 AI 按以下格式返回：

```
答案：B
位置：30%,45%
```

程序自动解析：
- `答案` 字段提取 A/B/C/D
- `位置` 字段提取百分比坐标，转换为屏幕绝对坐标后点击

## 适用场景

- 在线答题 / 考试自动辅助
- 手机投屏到电脑后自动答题
- 任何基于截图的 AI 问答自动化

## 依赖

| 包 | 用途 |
|---|---|
| `pyautogui` | 屏幕截图、鼠标点击 |
| `pillow` | 图片处理 |
| `requests` | HTTP API 调用 |
| `pyyaml` | 配置文件解析 |