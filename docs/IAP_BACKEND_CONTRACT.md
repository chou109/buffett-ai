# App 订阅后端约定

这份文档说明 iOS App 接入 Apple 自动续费订阅时，网站后端需要补上的生产能力。当前仓库中的 App 已经可以用 StoreKit 2 做本地商品和购买测试，但还没有把真实交易凭证交给服务器校验。

## 目标

- App 只负责发起购买、恢复购买和展示权益。
- 服务器负责验证 Apple 交易、保存订阅状态，并向研究接口返回可用权益。
- 网站原有访问方式继续保持，不要求网站用户购买 App 订阅。

## 建议接口

### `POST /api/app/subscriptions/sync`

App 在购买成功、恢复购买或启动时调用。

请求体示例

```json
{
  "transactionId": "Apple transaction id",
  "signedTransaction": "JWS signed transaction",
  "appAccountToken": "optional UUID"
}
```

服务器应使用 App Store Server API 或 Apple 的签名证书验证 JWS，检查 bundle id、商品 ID、环境、购买时间、到期时间、撤销时间和交易链。验证通过后，只保存最少的账号标识和订阅状态，不保存完整付款信息。

响应体示例

```json
{
  "active": true,
  "productId": "com.chou109.buffettai.monthly",
  "expiresAt": "2027-01-20T00:00:00Z",
  "entitlements": ["deep_research"]
}
```

### `GET /api/app/subscriptions/me`

App 启动或进入设置页时读取服务器当前权益。没有登录账号时可以先返回设备级的临时状态，正式跨设备恢复建议绑定应用账号或使用稳定的 `appAccountToken`。

### 研究接口的权益检查

完整估值报告接口应在服务器端再次检查 `deep_research` 权益。客户端的 `hasActiveSubscription` 只能控制页面体验，不能作为唯一授权条件。

服务器拒绝时建议返回 `402` 或统一的业务错误码，例如 `subscription_required`。免费研究资料接口仍可继续开放。

## Apple 通知

接收 App Store Server Notifications V2，并处理至少这些事件

- 初次购买和续费
- 续费失败与账期宽限
- 退款和撤销
- 订阅升级、降级和过期

通知中的签名必须在服务器验证。通知处理需要幂等，以 `notificationUUID` 和交易 ID 防止重复更新。收到退款或撤销时，立即收回深度研究权益。

## 生产上线前检查

1. App Store Connect 中创建与 App 一致的月度、年度商品。
2. 配置 Paid Apps Agreement、税务和收款资料。
3. 在服务器环境变量中保存 Apple 私钥和 Key ID，禁止写进 App 或 Git。
4. 配置生产与沙盒环境的 App Store Server API。
5. 完成购买、恢复、续费、退款、撤销和到期的真机测试。
6. 在隐私政策中说明订阅状态、交易标识和研究记录的使用方式。

## 当前边界

本仓库没有伪造 Apple 交易验证，也没有把网站报告接口改成收费接口。完成服务器接入前，App 里的购买能力只适合 StoreKit 本地配置和 TestFlight 沙盒验证。网站仍按原目录和原部署方式运行。
