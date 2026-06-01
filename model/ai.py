# ai.py
"""一次性 AI 调用：识别答案 + 定位选项位置 → 自动点击"""

import re
import random
import requests
from time import sleep
from utils.image_utils import capture_and_convert_to_base64, click_with_retry
import config


# ── 重试 ──

def retry_with_backoff(func, *args, max_retries=None, base_delay=None, max_delay=None, **kwargs):
    if max_retries is None:
        max_retries = config.MAX_RETRIES
    if base_delay is None:
        base_delay = config.RETRY_BASE_DELAY
    if max_delay is None:
        max_delay = config.RETRY_MAX_DELAY

    last_error = None
    for attempt in range(1, max_retries + 1):
        try:
            result = func(*args, **kwargs)
            if result is not None:
                return result
        except requests.Timeout:
            last_error = "请求超时"
        except requests.ConnectionError as e:
            last_error = f"连接错误: {e}"
        except requests.RequestException as e:
            last_error = str(e)
        except Exception as e:
            last_error = str(e)

        if attempt < max_retries:
            delay = min(base_delay * (2 ** (attempt - 1)), max_delay)
            jitter = random.uniform(0, delay * 0.3)
            print(f"  [重试 {attempt}/{max_retries}] 等待 {delay + jitter:.1f}s ...")
            sleep(delay + jitter)

    print(f"  操作失败（已重试 {max_retries} 次）: {last_error}")
    return None


# ── API 调用 ──

def _call_api(image_base64: str, text: str) -> str | None:
    url = config.API_BASE_URL
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {config.API_KEY}",
    }
    data = {
        "model": config.API_MODEL,
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": text},
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:image/png;base64,{image_base64}"},
                    },
                ],
            }
        ],
    }

    response = requests.post(url, headers=headers, json=data, timeout=60)

    if response.status_code == 200:
        result = response.json()
        content = result["choices"][0]["message"]["content"]
        content = content.replace("**", "")
        return content

    if response.status_code in (429, 500, 502, 503, 504):
        print(f"  [API 临时错误] HTTP {response.status_code}")
        return None

    print(f"[API 错误] HTTP {response.status_code}: {response.text[:300]}")
    return None


def send_to_ai(image_base64: str, text: str) -> str | None:
    return retry_with_backoff(_call_api, image_base64, text)


# ── 提示词：分析题目 + 定位选项 ──

QA_PROMPT = """分析图片中的题目和选项，选择正确答案。

请严格按以下格式返回（不要返回其他内容）：

答案：X
位置：x%,y%

说明：
- X 是 A/B/C/D 中的一个（只返回字母）
- x% 和 y% 是该正确选项在图片中的大致位置（百分比坐标，相对图片左上角）
- 例如：如果正确答案是 B，且 B 选项在图片中间偏上位置，返回 "位置：50%,25%"
- 坐标必须在该选项标签文字的中心附近"""


# ── 答案解析 + 位置解析 ──

def parse_answer_and_position(ai_text: str, qx: int, qy: int, qw: int, qh: int):
    """从AI返回文本中提取答案字母和对应的屏幕点击坐标

    Returns:
        (answer_letter, (click_x, click_y)) 或 (None, None)
    """
    if not ai_text:
        return None, None

    text = ai_text.strip()

    # ── 提取答案字母 ──
    answer = None
    patterns = [
        r"答案[是为：:\s]*([A-Da-d])",
        r"选择[：:\s]*([A-Da-d])",
        r"选[：:\s]*([A-Da-d])",
        r"\b([A-D])\b",
        r"[A-Da-d]",
    ]
    for pat in patterns:
        m = re.search(pat, text)
        if m:
            answer = m.group(1).upper()
            break

    if not answer:
        print("  [解析失败] 无法提取答案字母")
        return None, None

    # ── 提取位置百分比坐标 ──
    # 匹配 "位置：30%,45%" / "位置: 30%, 45%" / "位置：30% 45%" 等
    pos_match = re.search(r"位置\s*[:：]\s*([\d.]+)\s*%?\s*[,，\s]\s*([\d.]+)\s*%?", text)
    if not pos_match:
        # 尝试匹配 "x%,y%" 单独成行的格式
        pos_match = re.search(r"([\d.]+)\s*%\s*[,，]\s*([\d.]+)\s*%", text)

    if pos_match:
        try:
            x_pct = float(pos_match.group(1))
            y_pct = float(pos_match.group(2))
            # 约束在 0-100
            x_pct = max(0, min(100, x_pct))
            y_pct = max(0, min(100, y_pct))

            # 百分比 → 屏幕绝对坐标
            click_x = int(qx + qw * x_pct / 100)
            click_y = int(qy + qh * y_pct / 100)

            # 边界安全
            click_x = max(qx, min(click_x, qx + qw))
            click_y = max(qy, min(click_y, qy + qh))

            return answer, (click_x, click_y)
        except ValueError:
            pass

    print("  [解析失败] 无法提取选项位置坐标，使用估算位置")
    # 回退：用答案字母估算位置（垂直四等分）
    fallback_y = qy + qh * ({"A": 1, "B": 3, "C": 5, "D": 7}.get(answer, 4)) // 8
    fallback_x = qx + qw // 2
    return answer, (fallback_x, fallback_y)


# ── 主循环 ──

def run(regions, interval=None):
    """主循环：截图 → AI同时识别答案+位置 → 点击 → 等待自动跳转

    Args:
        regions: dict {"question": (x, y, w, h)}
        interval: 截图间隔
    """
    import pyautogui as pag

    if interval is None:
        interval = config.CAPTURE_INTERVAL

    qx, qy, qw, qh = regions["question"]

    last_img_base64 = None
    consecutive_failures = 0
    max_consecutive_failures = 5
    pause_mode = False

    print(f"模型: {config.API_MODEL}")
    print(f"截图间隔: {interval}s")
    print(f"题目区域: ({qx}, {qy}) {qw}×{qh}")
    print("(AI将自动识别答案和选项位置，无需标记ABCD)")
    print("按 Ctrl+C 停止\n")

    pag.FAILSAFE = True

    while True:
        try:
            # ── 暂停模式 ──
            if pause_mode:
                print(f"[暂停] 连续{consecutive_failures}次失败，等30s重启...")
                sleep(30)
                consecutive_failures = 0
                pause_mode = False
                continue

            # ── 截图 ──
            img_base64 = capture_and_convert_to_base64(regions["question"])
            if not img_base64:
                sleep(interval)
                continue

            if img_base64 == last_img_base64:
                print(".", end="", flush=True)
                sleep(interval)
                continue

            # ── 图片变化 → 处理 ──
            print("─" * 50)
            print("检测到新题目，发送到 AI ...")
            last_img_base64 = img_base64

            ai_response = send_to_ai(img_base64, QA_PROMPT)

            if not ai_response:
                consecutive_failures += 1
                last_img_base64 = None
                print("  [失败] AI 无响应，下一轮重试")
                if consecutive_failures >= max_consecutive_failures:
                    pause_mode = True
                print("─" * 50)
                sleep(interval)
                continue

            print(f"  AI回复: {ai_response}")

            answer, click_pos = parse_answer_and_position(
                ai_response, qx, qy, qw, qh
            )

            if answer and click_pos:
                consecutive_failures = 0
                pause_mode = False
                print(f"  答案: {answer}, 点击位置: {click_pos}")

                if click_with_retry(click_pos[0], click_pos[1]):
                    print(f"  ✅ 已点击选项 {answer}")
                    print(f"  等待 {config.NEXT_QUESTION_DELAY}s 自动跳转...")
                    sleep(config.NEXT_QUESTION_DELAY)
                    last_img_base64 = None  # 强制下一轮检测新题
                else:
                    consecutive_failures += 1
                    last_img_base64 = None
                    print("  [失败] 点击失败")
            else:
                consecutive_failures += 1
                last_img_base64 = None
                print(f"  [失败] 解析答案/位置失败")

            if consecutive_failures >= max_consecutive_failures:
                pause_mode = True

            print("─" * 50)
            sleep(interval)

        except KeyboardInterrupt:
            print("\n已停止")
            break
        except pag.FailSafeException:
            print("\n[安全停止] fail-safe 触发")
            break
        except Exception as e:
            consecutive_failures += 1
            print(f"\n[异常] {e}")
            if consecutive_failures >= max_consecutive_failures:
                pause_mode = True
            sleep(interval)


if __name__ == "__main__":
    regions = {"question": config.SCREENSHOT_REGION or (100, 20, 300, 400)}
    run(regions)