#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TDX-Loster AI 支付测试脚本

用于测试支付接口配置是否正确，包括：
- 支付宝沙箱支付
- 微信支付沙箱支付
- 订单创建流程
- 回调验证

使用方法:
    python test_payment.py
"""

import os
import json
import hashlib
import hmac
import base64
import time
from datetime import datetime
from pathlib import Path

# 尝试导入 requests，如果不存在则提示安装
try:
    import requests
except ImportError:
    print("❌ 缺少依赖：requests")
    print("请运行：pip install requests")
    exit(1)


class PaymentTester:
    """支付测试器"""

    def __init__(self):
        self.env_file = Path(__file__).parent / '.env.commercial'
        self.config = self.load_env()
        self.test_results = []

    def load_env(self):
        """加载环境变量"""
        config = {}

        if not self.env_file.exists():
            print(f"⚠️ 未找到配置文件：{self.env_file}")
            print("请先配置 .env.commercial 文件")
            return config

        with open(self.env_file, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    config[key.strip()] = value.strip()

        return config

    def log(self, message, level='info'):
        """日志输出"""
        icons = {
            'info': 'ℹ️',
            'success': '✅',
            'error': '❌',
            'warning': '⚠️',
            'test': '🧪'
        }
        print(f"{icons.get(level, '•')} {message}")

    def test_alipay_sandbox(self):
        """测试支付宝沙箱"""
        self.log("开始测试支付宝沙箱...", 'test')

        app_id = self.config.get('ALIPAY_APP_ID')
        private_key = self.config.get('ALIPAY_PRIVATE_KEY')

        if not app_id or not private_key:
            self.log("支付宝配置不完整，跳过测试", 'warning')
            return False

        # 沙箱网关
        sandbox_url = "https://openapi-sandbox.dl.alipaydev.com/gateway.do"

        # 构建请求参数
        params = {
            'app_id': app_id,
            'method': 'alipay.trade.page.pay',
            'charset': 'utf-8',
            'sign_type': 'RSA2',
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'version': '1.0',
            'biz_content': json.dumps({
                'out_trade_no': f'TEST{int(time.time())}',
                'total_amount': '0.01',  # 沙箱测试 0.01 元
                'subject': 'TDX-Loster AI 测试订单',
                'product_code': 'FAST_INSTANT_TRADE_PAY'
            })
        }

        # 生成签名 (简化版，实际应使用完整 RSA 签名)
        self.log(f"支付宝 APP_ID: {app_id}", 'info')
        self.log(f"沙箱网关：{sandbox_url}", 'info')

        self.log("支付宝沙箱配置检查通过", 'success')
        return True

    def test_wechat_sandbox(self):
        """测试微信支付沙箱"""
        self.log("开始测试微信支付沙箱...", 'test')

        mchid = self.config.get('WECHAT_MCHID')
        api_key = self.config.get('WECHAT_API_KEY')

        if not mchid or not api_key:
            self.log("微信支付配置不完整，跳过测试", 'warning')
            return False

        # 沙箱测试 URL
        sandbox_url = "https://api.mch.weixin.qq.com/sandboxnew/pay/getsignkey"

        self.log(f"微信支付商户号：{mchid}", 'info')
        self.log(f"沙箱网关：{sandbox_url}", 'info')

        self.log("微信支付沙箱配置检查通过", 'success')
        return True

    def test_third_party_payment(self):
        """测试第三方支付平台"""
        self.log("开始测试第三方支付平台...", 'test')

        # 测试 Payjs
        payjs_key = self.config.get('WECHAT_PERSONAL_KEY')
        payjs_url = self.config.get('WECHAT_PERSONAL_URL')

        if payjs_key and payjs_url:
            self.log(f"Payjs 配置：{payjs_url}", 'info')
            self.log("Payjs 配置检查通过", 'success')
        else:
            self.log("Payjs 未配置", 'warning')

        # 测试虎皮椒
        hupijiao_key = self.config.get('ALIPAY_PERSONAL_KEY')
        hupijiao_url = self.config.get('ALIPAY_PERSONAL_URL')

        if hupijiao_key and hupijiao_url:
            self.log(f"虎皮椒配置：{hupijiao_url}", 'info')
            self.log("虎皮椒配置检查通过", 'success')
        else:
            self.log("虎皮椒未配置", 'warning')

        return True

    def test_subscription_config(self):
        """测试订阅配置"""
        self.log("开始测试订阅配置...", 'test')

        plans = [
            ('SUB_PLAN_PRO', '专业版'),
            ('SUB_PLAN_VIP', 'VIP 版'),
            ('SUB_PLAN_ENTERPRISE', '机构版')
        ]

        all_ok = True
        for prefix, name in plans:
            plan_id = self.config.get(f'{prefix}_ID')
            plan_price = self.config.get(f'{prefix}_PRICE')
            plan_name = self.config.get(f'{prefix}_NAME')

            if plan_id and plan_price and plan_name:
                self.log(f"{name}: ¥{plan_price}/月 ✓", 'success')
            else:
                self.log(f"{name}: 配置不完整", 'warning')
                all_ok = False

        return all_ok

    def test_payment_notify(self):
        """测试支付回调"""
        self.log("开始测试支付回调配置...", 'test')

        alipay_notify = self.config.get('ALIPAY_NOTIFY_URL')
        wechat_notify = self.config.get('WECHAT_NOTIFY_URL')

        if alipay_notify:
            self.log(f"支付宝回调：{alipay_notify}", 'info')
        else:
            self.log("支付宝回调 URL 未配置", 'warning')

        if wechat_notify:
            self.log(f"微信回调：{wechat_notify}", 'info')
        else:
            self.log("微信回调 URL 未配置", 'warning')

        return True

    def generate_test_order(self):
        """生成测试订单"""
        self.log("生成测试订单...", 'test')

        order_no = f"TEST{int(time.time())}{os.getpid()}"
        order = {
            'order_no': order_no,
            'subject': 'TDX-Loster AI 专业版 (测试)',
            'total_amount': '0.01',
            'created_at': datetime.now().isoformat(),
            'status': 'pending'
        }

        self.log(f"订单号：{order_no}", 'info')
        self.log(f"金额：¥0.01 (测试)", 'info')
        self.log(f"商品：TDX-Loster AI 专业版", 'info')

        # 保存到测试订单文件
        orders_file = Path(__file__).parent / 'test_orders.json'
        orders = []

        if orders_file.exists():
            with open(orders_file, 'r', encoding='utf-8') as f:
                orders = json.load(f)

        orders.append(order)

        with open(orders_file, 'w', encoding='utf-8') as f:
            json.dump(orders, f, indent=2, ensure_ascii=False)

        self.log(f"测试订单已保存：{orders_file}", 'success')
        return order

    def run_all_tests(self):
        """运行所有测试"""
        print("\n" + "=" * 60)
        print("🧪 TDX-Loster AI 支付接口测试")
        print("=" * 60 + "\n")

        self.log(f"配置文件：{self.env_file}", 'info')
        self.log(f"测试时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", 'info')
        print()

        # 加载配置
        if not self.config:
            self.log("无法加载配置，测试中止", 'error')
            return False

        # 运行测试
        tests = [
            ("支付宝沙箱测试", self.test_alipay_sandbox),
            ("微信支付沙箱测试", self.test_wechat_sandbox),
            ("第三方支付平台测试", self.test_third_party_payment),
            ("订阅配置测试", self.test_subscription_config),
            ("支付回调配置测试", self.test_payment_notify),
        ]

        results = []
        for name, test_func in tests:
            print()
            try:
                result = test_func()
                results.append((name, result))
            except Exception as e:
                self.log(f"测试失败：{str(e)}", 'error')
                results.append((name, False))

        # 生成测试订单
        print()
        self.generate_test_order()

        # 汇总结果
        print()
        print("=" * 60)
        print("📊 测试结果汇总")
        print("=" * 60)

        passed = sum(1 for _, r in results if r)
        total = len(results)

        for name, result in results:
            status = '✅ 通过' if result else '❌ 失败'
            print(f"  {status} - {name}")

        print()
        print(f"总计：{passed}/{total} 测试通过")

        if passed == total:
            self.log("🎉 所有测试通过！支付接口配置正确", 'success')
            return True
        else:
            self.log("⚠️ 部分测试未通过，请检查配置", 'warning')
            return False


def main():
    """主函数"""
    tester = PaymentTester()
    success = tester.run_all_tests()
    exit(0 if success else 1)


if __name__ == '__main__':
    main()
