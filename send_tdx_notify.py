#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
TDX-Loster AI 项目变现通知脚本
发送项目启动、进展、收益等通知到 QQ
"""

import json
import os
from datetime import datetime


def send_qq_notify(message: str, notify_type: str = "info"):
    """发送 QQ 通知（支持 PushPlus 和 go-cqhttp 双通道）"""

    # 配置项
    PUSHPLUS_TOKEN = os.getenv("PUSHPLUS_TOKEN", "")
    QQ_BOT_WEBHOOK = os.getenv("QQ_BOT_WEBHOOK", "http://127.0.0.1:5000/send_msg")
    QQ_USER_ID = os.getenv("QQ_USER_ID", "13291282100")

    # 优先使用 PushPlus
    if PUSHPLUS_TOKEN:
        return _send_pushplus(message, notify_type, PUSHPLUS_TOKEN)

    # 降级到 go-cqhttp
    if QQ_BOT_WEBHOOK and "127.0.0.1" in QQ_BOT_WEBHOOK:
        return _send_gocqhttp(message, notify_type, QQ_BOT_WEBHOOK, QQ_USER_ID)

    print("⚠️  未配置任何通知渠道")
    print(f"通知内容：{message}")
    return False


def _send_pushplus(message: str, notify_type: str, token: str) -> bool:
    """通过 PushPlus 发送 QQ/微信推送"""
    try:
        import requests
        payload = {
            "token": token,
            "title": "💰 TDX 变现计划",
            "content": message,
            "template": "markdown" if notify_type == "success" else "html"
        }
        response = requests.post(
            "http://www.pushplus.plus/send",
            json=payload,
            timeout=10
        )
        if response.status_code == 200:
            result = response.json()
            if result.get("code") == 200:
                print(f"✅ PushPlus 推送成功：{notify_type}")
                return True
            else:
                print(f"❌ PushPlus 推送失败：{result.get('msg')}")
                return False
        else:
            print(f"❌ PushPlus 请求失败：{response.status_code}")
            return False
    except Exception as e:
        print(f"❌ PushPlus 发送异常：{e}")
        return False


def _send_gocqhttp(message: str, notify_type: str, webhook: str, user_id: str) -> bool:
    """通过 go-cqhttp 发送 QQ 消息"""
    try:
        import requests
        payload = {
            "message_type": "private_message",
            "user_id": user_id,
            "message": message
        }
        response = requests.post(
            webhook,
            json=payload,
            timeout=10
        )
        if response.status_code == 200:
            print(f"✅ QQ 通知发送成功：{notify_type}")
            return True
        else:
            print(f"❌ QQ 通知发送失败：{response.status_code}")
            return False
    except Exception as e:
        print(f"❌ 发送异常：{e}")
        return False


def send_project_start():
    """发送项目启动通知"""
    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    message = f"""【💰 TDX 变现计划启动】{now}

🚀 项目已正式启动！

📋 执行内容:
• TDX-Loster AI 股票分析服务
• 目标：首月 1 万收入

💰 定价策略:
• 免费版：0 元 (引流)
• 专业版：99 元/月 (首发优惠)
• VIP 版：599 元/月
• 机构版：2999 元/月

📈 收益预测:
• 第 1 个月：100 用户，3 付费 = 600 元
• 第 2 个月：300 用户，15 付费 = 3000 元
• 第 3 个月：800 用户，56 付费 = 1.1 万

📋 今日任务:
✅ 创建变现计划文档
✅ 准备营销文案
⏳ 配置支付接口
⏳ 发送推广内容

🔗 项目路径:
tdx-loster-ai/MONETIZATION_PLAN.md

请留意后续进展通知！"""

    send_qq_notify(message, "info")
    return message


def send_daily_progress(day: int = 1, users: int = 0, paid: int = 0, revenue: float = 0):
    """发送每日进展通知"""
    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    message = f"""【📊 TDX 变现进展 - 第{day}天】{now}

📈 今日数据:
• 新增用户：{users} 人
• 付费用户：{paid} 人
• 今日收入：{revenue} 元

📋 完成的任务:
• 营销文案发布
• 用户反馈收集
• 产品优化迭代

⚠️ 需要关注:
• 用户转化率
• 付费意愿
• 竞品动态

🎯 本月目标:
• 用户：100 人
• 付费：3 人
• 收入：600 元

继续加油！💪"""

    send_qq_notify(message, "info")
    return message


def send_milestone( milestone_name: str, achieved: bool = True):
    """发送里程碑通知"""
    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    emoji = "🎉" if achieved else "💪"
    status = "已完成" if achieved else "进行中"

    message = f"""【{emoji} 里程碑达成】{now}

🏆 里程碑：{milestone_name}
✅ 状态：{status}

继续保持！更多里程碑等着我们！🚀"""

    send_qq_notify(message, "success" if achieved else "info")
    return message


def send_revenue_report(week: int = 1, revenue: float = 0, users: int = 0, paid: int = 0):
    """发送收益周报"""
    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    message = f"""【💰 TDX 变现周报 - 第{week}周】{now}

📊 本周数据:
• 总收入：{revenue} 元
• 新增用户：{users} 人
• 付费用户：{paid} 人
• 转化率：{paid/users*100 if users > 0 else 0:.1f}%

📈 累计数据:
• 总用户：{users} 人
• 总付费：{paid} 人
• 总收入：{revenue} 元

🎯 下周目标:
• 收入目标：{revenue*1.5} 元
• 用户目标：{int(users*1.5)} 人

继续加油！💪"""

    send_qq_notify(message, "success")
    return message


def send_phase1_complete():
    """发送第一阶段完成通知"""
    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    message = f"""【🎉 TDX 变现计划 - 第一阶段完成】{now}

✅ 已完成工作:

📄 创建文档:
• MONETIZATION_PLAN.md (变现计划)
• PRICING.md (定价策略)
• MARKETING_COPY.md (营销文案)
• PAYMENT_CONFIG.md (支付配置指南)
• landing-page.html (产品落地页)
• test_payment.py (支付测试)

💰 产品定价:
• 免费版：0 元 (引流)
• 专业版：99 元/月 (首发)
• VIP 版：599 元/月
• 机构版：2999 元/月

📊 明日任务:
⏳ 注册支付服务商 (支付宝/微信)
⏳ 配置支付参数
⏳ 准备推广图片
⏳ 发布第一篇营销文案

📈 预计收益:
• 第 1 个月：600 元
• 第 2 个月：3000 元
• 第 3 个月：1.1 万

🔗 项目路径:
tdx-loster-ai/landing-page.html

第一阶段进展顺利！明天继续！🚀"""

    send_qq_notify(message, "success")
    return message


if __name__ == "__main__":
    import sys

    # 根据参数选择发送的通知类型
    if len(sys.argv) > 1:
        action = sys.argv[1]
        if action == "start":
            msg = send_project_start()
        elif action == "phase1":
            msg = send_phase1_complete()
        elif action == "daily":
            msg = send_daily_progress()
        elif action == "milestone":
            msg = send_milestone("支付配置完成")
        else:
            msg = send_project_start()
    else:
        # 默认发送第一阶段完成通知
        msg = send_phase1_complete()

    print("\n✅ 通知已发送！")
    print("\n通知内容预览:")
    print(msg)
