# Buffett AI

> 面向长期投资研究的原生 iOS 客户端。连接现有 Buffett AI 研究服务，提供公司检索、公开资料研究、估值推导、研究结论与 Apple 内购订阅基础能力。

<p>
  <img src="https://img.shields.io/badge/platform-iOS%2017%2B-0A7B5C?style=flat-square" alt="iOS 17+" />
  <img src="https://img.shields.io/badge/Swift-SwiftUI-F05138?style=flat-square" alt="SwiftUI" />
  <img src="https://img.shields.io/badge/StoreKit-2-111111?style=flat-square" alt="StoreKit 2" />
  <img src="https://img.shields.io/badge/status-MVP%20foundation-8A6A2F?style=flat-square" alt="MVP foundation" />
</p>

## 项目定位

Buffett AI 由现有研究网站和独立 iOS App 组成。网站继续运行在现有服务上，iOS App 通过 HTTPS API 访问研究能力，二者共享后端能力但保持独立发布。

App 的定位是研究工具。它用于整理公开资料、展示估值推导、对比经营证据和记录研究过程。产品文案与交互不把模型结论包装成个性化投资顾问意见，也不提供交易执行功能。

## 已实现模块

| 模块 | 当前能力 | 状态 |
| --- | --- | --- |
| 原生 App 壳 | SwiftUI Tab 导航、首页、搜索、设置 | 已完成基础骨架 |
| 公司检索 | 调用现有 `/api/find`，展示证券代码和市场 | 已完成 |
| 研究流程 | 触发 `/api/research/{ticker}`，轮询资料准备状态 | 已完成接口层 |
| 研究报告 | 读取 `/api/report`，显示结论、价格、安全边际、风险、估值推导、财务明细和证据来源 | 已完成主流程 |
| 研究互动 | App 内继续追问、调整估值假设并重新计算 | 已完成基础能力 |
| 研究记录 | 自选公司和保存当前研究判断 | 已完成基础能力 |
| 历史报告 | 查看已保存判断和当时的研究报告 | 已完成基础能力 |
| 财报附件 | 从 App 导入 PDF、TXT 或 CSV，并关联到后续追问 | 已完成基础能力 |
| 行情图表 | 展示报告返回的收盘价趋势 | 已完成基础能力 |
| 订阅基础 | Debug 可加载本地 StoreKit，Release 默认关闭订阅入口 | 等待正式内购上线 |
| 服务器权益 | 预留交易校验和订阅权益接口 | 待接入生产校验 |

## 产品边界

- 研究内容来自现有 Buffett AI 后端和公开资料来源。
- App 不保存或暴露 DeepSeek、数据源或服务器密钥。
- 订阅功能只能解锁 App 内已经存在的数字内容和研究能力。
- 生产环境必须在 App Store Connect 配置真实商品，并在服务器端验证交易状态。
- 如果在中国区或其他地区提供收费投资分析，需要先确认当地金融信息和证券投资咨询合规要求。

## 架构概览

```text
┌──────────────────────────┐
│ Buffett AI iOS           │
│ SwiftUI + StoreKit 2     │
└─────────────┬────────────┘
              │ HTTPS
              ▼
┌──────────────────────────┐
│ 现有 Buffett AI 服务      │
│ 研究、财报、估值、问答     │
└─────────────┬────────────┘
              │
              ▼
┌──────────────────────────┐
│ App Store Server API      │
│ 交易验证、续费、退款通知   │
└──────────────────────────┘
```

网站不迁移、不覆盖，也不把 DeepSeek Key 放入 App。App 只持有公开 API 地址和公开的 StoreKit 商品标识符。
App 服务端网关、部署方式和上架后的连接路径见 [`docs/APP_SERVER_CONNECTION.md`](docs/APP_SERVER_CONNECTION.md)。


## 仓库组成

| 目录 | 作用 | 发布关系 |
| --- | --- | --- |
| `Website/` | 现有 Buffett AI 网站和后端 | 继续部署到 `macmini.blog`，保持现状 |
| `BuffettAI/` | 独立 SwiftUI iOS App | 通过 HTTPS API 连接网站后端，单独提交 App Store |
| `AppBackend/` | iOS App 专用 HTTPS API 网关 | 可部署到 `api.macmini.blog`，转发到现有研究服务 |
| `docs/` | 上架清单和工程说明 | 不参与运行时 |

网站和 App 共享研究接口，代码、构建、签名和发布流程彼此分开。修改 App 不会覆盖网站，网站部署也不会覆盖 App 工程。

## 目录结构

```text
BuffettAI/
├── BuffettAI/          # 独立 iOS App 源码和 Xcode 工程
│   ├── App/            # App 入口和全局配置
│   ├── Core/           # API、模型、网络错误、订阅管理
│   ├── Features/       # 首页、研究详情和设置
│   └── Resources/      # Asset Catalog、隐私清单、StoreKit 配置
├── Website/            # 现有研究网站，独立于 iOS App
│   ├── backend/        # FastAPI 后端
│   ├── frontend/       # React/Next.js 网站源码
│   ├── deploy/         # 部署说明
│   └── scripts/        # 网站维护脚本
└── docs/               # 上架与维护文档
```

## 本地运行

### 环境要求

- macOS
- Xcode 26 或更新版本
- iOS 17 或更新版本的模拟器或真机
- 一个可访问的 Buffett AI HTTPS 后端

### 打开项目

```bash
open BuffettAI/BuffettAI.xcodeproj
```

在 Xcode 中选择 `BuffettAI` Scheme，确认 Signing & Capabilities 使用你自己的 Team，直接运行即可。默认 API 地址为 `https://macmini.blog`，它可以在 `BuffettAI/App/AppConfig.swift` 中修改。

### StoreKit 本地测试

项目包含本地 StoreKit 配置文件。它只用于模拟购买，不会产生真实扣款。正式环境需要在 App Store Connect 创建相同的商品标识符

```text
com.chou109.buffettai.monthly
com.chou109.buffettai.yearly
```

## 订阅上线前必须完成

1. 在 App Store Connect 创建月度和年度自动续费订阅。
2. 接受 Paid Apps Agreement，填写银行和税务信息。
3. 在服务器接入 App Store Server API，验证 StoreKit 交易签名。
4. 接收 App Store Server Notifications，处理续费、退款、撤销和账期变化。
5. 为用户提供恢复购买入口。
6. 完成隐私政策、数据删除说明、客服入口和 App Review 测试账号或演示模式。
7. 在 TestFlight 真机测试不同地区、退款和订阅到期场景。

订阅服务器需要实现的接口、交易校验和通知处理见 [`docs/IAP_BACKEND_CONTRACT.md`](docs/IAP_BACKEND_CONTRACT.md)。当前 App 的 StoreKit 代码和本地配置用于开发测试，不能替代生产服务器校验。

### 免费首发模式

当前 Release 配置将 `BUFFETT_SUBSCRIPTIONS_ENABLED` 设为 `NO`。正式内购尚未配置时，App 不显示订阅入口，研究页也不会因为本地没有购买记录而隐藏完整报告。Debug 配置仍保留本地 StoreKit 测试，便于后续接入 App Store Connect 商品。

## 发布流程

```text
开发调试 → StoreKit 本地测试 → 真机回归 → TestFlight
       → App Store Connect 填写元数据 → App Review → 正式发布
```

Xcode 可以自动管理开发证书、发布证书和 Provisioning Profile。正式发布时使用自己的 Apple Developer Team，不要提交个人机器上的签名文件或密钥。

## 安全要求

- API Key 只保存在后端环境变量中。
- App 内不写入 DeepSeek Key、数据库密码或 App Store Connect 私钥。
- 生产 API 必须使用 HTTPS。
- 交易凭证由服务器校验，App 只读取服务器返回的权益状态。
- `.env`、证书、Provisioning Profile、用户数据和生产日志不进入 Git。

## 后续路线图

- [ ] 接入服务器端 Apple 交易验证
- [ ] 接入订阅权益和退款状态同步
- [ ] 增加报告详情、估值推导和证据来源页面
- [ ] 增加研究记录与跨设备同步
- [ ] 增加通知和最新财报提醒
- [ ] 完成隐私政策、服务条款和金融研究工具合规审核
- [ ] 完成 TestFlight 外部测试和 App Review 提交

## 贡献与反馈

提交问题时请附上 iOS 版本、App 版本、复现步骤和脱敏日志。请不要上传任何 API Key、Apple 交易凭证原文、用户资料或服务器配置。

## 许可

当前仓库为项目内部开发仓库。正式开源或商业发布前，请补充明确的许可证、第三方依赖清单、隐私政策和服务条款。




