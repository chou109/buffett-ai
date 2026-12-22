# Buffett AI App Store 上架清单

## 账号与主体

- [ ] Apple Developer Program 账号
- [ ] 个人或公司主体名称确认
- [ ] 公司账号准备 D-U-N-S、官网和企业邮箱
- [ ] 开启 Apple Account 双重认证
- [ ] App Store Connect Account Holder 完成协议签署

## 产品与合规

- [ ] 明确研究工具定位，不提供交易执行
- [ ] 完成投资研究、数据来源和免责声明审核
- [ ] 确认目标国家或地区的金融信息合规要求
- [ ] 准备隐私政策、服务条款和用户数据删除流程
- [ ] 将 `/privacy`、`/terms` 和 `/support` 页面部署到公开 HTTPS 域名
- [ ] 创建并验证 `support@macmini.blog` 支持邮箱，或替换为实际支持邮箱
- [ ] 若支持账号注册，App 内提供删除账号入口

## 工程与签名

- [ ] 注册 Bundle ID
- [ ] 配置 App capability
- [ ] 使用 Xcode 自动管理签名或在开发者后台手动创建证书和描述文件
- [ ] 设置版本号和 Build 号
- [ ] 真机安装和回归

## 内购与订阅

- [x] Release 默认关闭订阅入口，免费首发时不依赖本地 StoreKit 商品
- [ ] 接受 Paid Apps Agreement
- [ ] 填写银行和税务信息
- [ ] 创建月度和年度自动续费订阅
- [ ] 配置本地 StoreKit 测试
- [ ] 完成购买、恢复、续费、退款、撤销和到期测试
- [ ] 服务器接入 App Store Server API
- [ ] 配置 App Store Server Notifications

## 商店页面

- [ ] App 名称、图标、截图和预览视频
- [ ] 副标题、描述、关键词和支持网址
- [ ] 年龄分级问卷
- [ ] 隐私营养标签
- [ ] 辅助功能说明
- [ ] App Review Notes、测试账号或演示模式

## 发布验证

- [ ] TestFlight 内部测试
- [ ] TestFlight 外部测试
- [ ] 检查弱网、无网络、接口超时和服务维护状态
- [ ] 检查不同地区的商品价格和订阅文案
- [ ] 上传归档并通过 App Store Connect 校验
- [ ] 提交 App Review


