# main.py
"""screenshot-qa-ai — 截图AI自动问答
流程：框选题目区域 → AI同时识别答案+选项位置 → 自动点击 → 等待自动跳转下一题
"""

import sys
import config
from utils.region_selector import select_setup_regions
from utils.image_utils import capture_and_save_image


def print_banner():
    print("=" * 54)
    print("  Screenshot QA AI — AI自动识别答案+位置")
    print("  框选题目区 → AI分析 → 自动点击答案")
    print("=" * 54)


def main():
    print_banner()

    if config.API_KEY == "your-api-key-here":
        print("\n[警告] 请先在 config.py 中配置 API_KEY")
        print("继续运行将仅测试截图\n")
        test_only = True
    else:
        test_only = False

    print("\n请框选题目区域（需包含题目和ABCD选项）:")

    regions = select_setup_regions()

    if regions is None:
        print("\n已取消，退出")
        return

    qx, qy, qw, qh = regions["question"]

    print(f"\n{'=' * 46}")
    print(f"  题目区域: ({qx}, {qy}) {qw}×{qh}")
    print(f"  (点击正确选项后自动等待跳转到下一题)")
    print(f"{'=' * 46}\n")

    if test_only:
        capture_and_save_image(regions["question"], "test_question.png")
        print("截图已保存: test_question.png，请检查")
        print("确认无误后配置 API_KEY 重新运行")
        return

    print("即将开始自动答题，请确保答题页面已显示题目")
    confirm = input("输入 y 开始: ").strip().lower()
    if confirm != "y":
        print("已退出")
        return

    print(f"\n启动 (模型: {config.API_MODEL})，按 Ctrl+C 停止\n")

    try:
        from model.ai import run
        run(regions)
    except KeyboardInterrupt:
        print("\n已终止")
    except Exception as e:
        print(f"运行出错: {e}")


if __name__ == "__main__":
    main()