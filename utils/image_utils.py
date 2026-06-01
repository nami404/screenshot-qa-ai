# image_utils.py
import pyautogui
import base64
from io import BytesIO
from time import sleep
import config


def capture_and_convert_to_base64(region):
    """截取屏幕指定区域并转换为base64编码（带重试）"""
    last_error = None
    for attempt in range(1, config.SCREENSHOT_RETRIES + 1):
        try:
            screenshot = pyautogui.screenshot(region=region)
            img_byte_arr = BytesIO()
            screenshot.save(img_byte_arr, format="PNG")
            img_byte_arr.seek(0)
            img_base64 = base64.b64encode(img_byte_arr.read()).decode("utf-8")

            if not img_base64 or len(img_base64) < 10:
                last_error = "无效的 Base64 数据"
                print(f"  [截图重试 {attempt}/{config.SCREENSHOT_RETRIES}] 数据无效")
                sleep(0.5)
                continue

            return img_base64
        except pyautogui.FailSafeException:
            raise
        except Exception as e:
            last_error = str(e)
            if attempt < config.SCREENSHOT_RETRIES:
                print(f"  [截图重试 {attempt}/{config.SCREENSHOT_RETRIES}] {e}")
                sleep(0.5)

    print(f"截图失败（已重试 {config.SCREENSHOT_RETRIES} 次）: {last_error}")
    return None


def capture_and_save_image(region, file_name="screenshot.png"):
    """截取屏幕指定区域并保存到本地"""
    try:
        screenshot = pyautogui.screenshot(region=region)
        screenshot.save(file_name)
        print(f"本地图片已保存为 '{file_name}'")
    except Exception as e:
        print(f"截图保存失败: {e}")


def click_with_retry(x, y, retries=None):
    """点击指定坐标（带重试）"""
    if retries is None:
        retries = config.CLICK_RETRIES

    for attempt in range(1, retries + 1):
        try:
            pyautogui.click(x, y)
            return True
        except Exception as e:
            if attempt < retries:
                print(f"  [点击重试 {attempt}/{retries}] ({x}, {y}) 失败: {e}")
                sleep(0.5)
            else:
                print(f"  [点击失败] ({x}, {y})，已重试 {retries} 次: {e}")
    return False