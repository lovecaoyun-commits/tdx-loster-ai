# 💳 TDX-Loster AI 支付接口配置指南

**创建时间**: 2026-04-05
**状态**: 📝 配置中

---

## 🎯 配置目标

为 TDX-Loster AI 股票分析服务配置支付接口，支持：
- 支付宝个人收款
- 微信支付商户
- 订阅制扣款
- 订单管理

---

## 📋 推荐方案

### 方案 A：个人/小微企业快速方案 (推荐)

**适用场景**: 快速上线，低成本验证

| 接口 | 方案 | 费率 | 到账时间 |
|------|------|------|----------|
| 支付宝 | 个人收款码 (加密) | 0% | 实时 |
| 微信 | 微信收款商业版 | 0.6% | T+1 |

**优点**:
- ✅ 无需营业执照 (支付宝个人版)
- ✅ 10 分钟即可上线
- ✅ 费率为 0 或极低

**缺点**:
- ⚠️ 不支持自动续费
- ⚠️ 需要用户手动付款

---

### 方案 B：企业标准方案

**适用场景**: 正规化运营，支持自动续费

| 接口 | 方案 | 费率 | 到账时间 |
|------|------|------|----------|
| 支付宝 | 企业账户 + 订阅 API | 0.6% | T+1 |
| 微信 | 微信支付商户 + 分账 | 0.6% | T+1 |

**优点**:
- ✅ 支持自动续费订阅
- ✅ 合规正规
- ✅ 支持退款/对账

**缺点**:
- ⚠️ 需要营业执照
- ⚠️ 审核周期 3-5 天

---

## 🔧 配置步骤

### 步骤 1: 支付宝配置

#### 1.1 个人快速方案

**方案 A1**: 使用「收钱码」+ 手动确认

1. 打开支付宝 → 收付款 → 二维码收款
2. 保存收款码图片
3. 在 Landing Page 展示收款码
4. 用户付款后，系统自动/手动确认

**方案 A2**: 使用第三方平台 (推荐)

| 平台 | 网址 | 费率 | 特点 |
|------|------|------|------|
| 易支付 | yizhifu.com | 1-2% | 个人可用 |
| 码支付 | mapi.com | 1-2% | 支持订阅 |
| Payjs | payjs.cn | 0.6% | 微信官方 |

**配置步骤**:
```bash
# 1. 注册上述任一平台
# 2. 绑定支付宝账号
# 3. 获取 API Key
# 4. 填入 .env.commercial
```

#### 1.2 企业方案

1. 访问 [支付宝开放平台](https://open.alipay.com/)
2. 注册企业账号
3. 创建应用 → 网页/移动应用
4. 签约产品：**电脑网站支付** + **订阅产品**
5. 获取配置参数：
   - `ALIPAY_APP_ID`
   - `ALIPAY_PRIVATE_KEY`
   - `ALIPAY_PUBLIC_KEY`

---

### 步骤 2: 微信支付配置

#### 2.1 个人快速方案

**方案 A1**: 微信收款商业版

1. 打开微信 → 搜索「微信收款商业版」
2. 注册商户 (个体户/企业)
3. 获取收款链接
4. 在 Landing Page 嵌入

**方案 A2**: 使用第三方平台

同上，使用易支付/码支付等支持微信的平台

#### 2.2 企业方案

1. 访问 [微信支付商户平台](https://pay.weixin.qq.com/)
2. 注册企业账号
3. 完成认证 (需营业执照)
4. 签约产品：**JSAPI 支付** + **免密支付/委托代扣**
5. 获取配置参数：
   - `WECHAT_MCHID`
   - `WECHAT_APPID`
   - `WECHAT_API_KEY`

---

## 🔐 环境变量配置

编辑 `.env.commercial` 文件：

```ini
# ========== 支付配置 ==========

# --- 支付宝配置 ---
PAYMENT_ALIPAY_ENABLED=true
PAYMENT_ALIPAY_MODE=sandbox  # sandbox | production

# 个人方案 (第三方平台)
ALIPAY_PERSONAL_URL=https://your-pay-gateway.com/alipay
ALIPAY_PERSONAL_KEY=your_api_key_here

# 企业方案 (官方 API)
ALIPAY_APP_ID=2021001234567890
ALIPAY_PRIVATE_KEY=MIIEvQIBADANBgkq...
ALIPAY_PUBLIC_KEY=MIIBIjANBgkq...
ALIPAY_NOTIFY_URL=https://your-domain.com/api/payment/alipay/notify

# --- 微信支付配置 ---
PAYMENT_WECHAT_ENABLED=true
PAYMENT_WECHAT_MODE=sandbox  # sandbox | production

# 个人方案 (第三方平台)
WECHAT_PERSONAL_URL=https://your-pay-gateway.com/wechat
WECHAT_PERSONAL_KEY=your_api_key_here

# 企业方案 (官方 API)
WECHAT_MCHID=1234567890
WECHAT_APPID=wx1234567890abcdef
WECHAT_API_KEY=your_32_char_api_key_here
WECHAT_NOTIFY_URL=https://your-domain.com/api/payment/wechat/notify

# --- 支付订阅配置 ---
# 专业版 (99 元/月)
SUB_PLAN_PRO_ID=plan_pro_monthly
SUB_PLAN_PRO_PRICE=99
SUB_PLAN_PRO_NAME=TDX-Loster AI 专业版

# VIP 版 (599 元/月)
SUB_PLAN_VIP_ID=plan_vip_monthly
SUB_PLAN_VIP_PRICE=599
SUB_PLAN_VIP_NAME=TDX-Loster AI VIP 版

# 机构版 (2999 元/月)
SUB_PLAN_ENTERPRISE_ID=plan_enterprise_monthly
SUB_PLAN_ENTERPRISE_PRICE=2999
SUB_PLAN_ENTERPRISE_NAME=TDX-Loster AI 机构版

# --- 通用配置 ---
# 支付成功回调 URL
PAYMENT_SUCCESS_URL=https://your-domain.com/payment/success
PAYMENT_CANCEL_URL=https://your-domain.com/payment/cancel

# 订单超时时间 (分钟)
PAYMENT_ORDER_TIMEOUT=30

# 是否启用沙箱模式
PAYMENT_SANDBOX=true
```

---

## 🧪 测试流程

### 1. 沙箱测试

```bash
# 进入项目目录
cd tdx-loster-ai

# 运行支付测试脚本
python test_payment.py
```

### 2. 测试用例

| 用例 | 预期结果 | 状态 |
|------|----------|------|
| 创建订单 | 返回订单号 | ⏳ 待测 |
| 支付宝扫码支付 | 跳转支付页面 | ⏳ 待测 |
| 微信扫码支付 | 显示收款码 | ⏳ 待测 |
| 支付成功回调 | 更新订单状态 | ⏳ 待测 |
| 订单超时取消 | 自动关闭订单 | ⏳ 待测 |

---

## 📦 推荐支付服务商

### 国内用户 (推荐)

| 服务商 | 支持 | 费率 | 推荐指数 |
|--------|------|------|----------|
| **Payjs** | 微信官方 | 0.6% | ⭐⭐⭐⭐⭐ |
| **虎皮椒** | 支付宝 + 微信 | 1-2% | ⭐⭐⭐⭐ |
| **易支付** | 支付宝 + 微信 | 1-2% | ⭐⭐⭐ |

### 国际用户

| 服务商 | 支持 | 费率 | 推荐指数 |
|--------|------|------|----------|
| **Stripe** | 信用卡 | 2.9% + $0.3 | ⭐⭐⭐⭐⭐ |
| **PayPal** | 全球支付 | 3.9% + 固定费 | ⭐⭐⭐⭐ |

---

## ⚠️ 合规提示

1. **个人收款限制**:
   - 单笔不超过 500 元 (避免触发风控)
   - 日累计不超过 5000 元
   - 建议用户备注订单号

2. **订阅制要求**:
   - 必须明确告知扣款周期
   - 提供取消订阅入口
   - 支持退款政策

3. **资金安全**:
   - 启用 HTTPS
   - 签名验证回调
   - 定期对账

---

## 🚀 快速上线方案

如果时间紧迫，采用以下方案：

### Day 1 (今天): 手动收款方案

1. 在 Landing Page 展示个人收款码
2. 用户付款后，添加微信/QQ 人工开通
3. 用 Excel 记录订单

**优点**: 10 分钟上线，零成本验证

### Day 2-3: 半自动方案

1. 注册 Payjs/虎皮椒
2. 接入支付网关
3. 自动开通会员

**优点**: 用户体验好，自动化

### Day 7+: 企业方案

1. 注册企业账户
2. 接入官方 API
3. 支持自动续费

---

## 📞 技术支持

遇到问题可查阅：
- [支付宝开放文档](https://opendocs.alipay.com/)
- [微信支付开发文档](https://pay.weixin.qq.com/wiki/doc/api/)
- [Payjs 文档](https://payjs.cn/docs)

---

<div align="center">

**💰 支付配置完成后即可开始收款！**

*更新时间：2026-04-05 11:08*

</div>
