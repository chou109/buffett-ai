# Buffett AI App API

这是独立的 iOS App API 网关。它只暴露 App 需要的研究接口，再转发到现有 Buffett AI 研究服务。

## 密钥边界

- iOS App 只保存公开的 HTTPS API 地址和 StoreKit 商品标识符。
- DeepSeek Key、数据库密码和数据源凭证继续保存在研究服务服务器的环境变量中。
- `AppBackend` 不接收或返回任何上游 API Key。
- `.env` 只放在服务器上，不能放进 App、静态网站或 Git。

现有研究服务已经在 `Website/backend/language.py` 中从服务器环境变量读取 `DEEPSEEK_API_KEY`。App API 网关不需要把这个 Key 复制一份到客户端。

## 本地启动

```bash
cd AppBackend
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
cp .env.example .env
# 修改 .env 中的 BUFFETT_APP_UPSTREAM_URL
.venv/bin/python -m app
```

默认监听 `127.0.0.1:3117`。生产环境应使用 Nginx 或其他 HTTPS 反向代理公开域名，例如 `https://api.macmini.blog`，不要直接开放 3117。

## 生产连接

```text
iOS App
  │ HTTPS https://api.macmini.blog
  ▼
AppBackend 网关
  │ HTTPS 服务器到服务器
  ▼
现有研究服务 https://macmini.blog
  │
  └─ DEEPSEEK_API_KEY 只存在服务器环境变量
```

当前 App 默认地址仍是 `https://macmini.blog`，这样新网关还没有部署时不会中断已有功能。网关部署并完成健康检查后，把 App 的 `BUFFETT_API_BASE_URL` 改为 `https://api.macmini.blog`，再提交新的 App 版本。

## 暴露的接口

网关只转发 App 当前需要的接口：

- `/api/home`
- `/api/find`
- `/api/report`
- `/api/research/{ticker}`
- `/api/watch/{ticker}`
- `/api/ask`
- `/api/decisions`
- `/api/decisions/{id}`
- `/api/context`
- `/api/upload`

其他 Website 管理接口不会通过这个网关暴露。

## 上线前必须补充

- 使用独立子域名和有效 TLS 证书
- Nginx 限制请求频率和上传大小
- 服务器端增加账号或设备级认证
- 对上传文件做类型、大小和内容安全检查
- 让上游研究服务只接受来自网关的内部请求，或配置服务器间认证头
- 记录脱敏的请求耗时和错误码，禁止记录 API Key、用户文件和完整研究内容
- 监控 `/health`、上游超时、5xx 和 DeepSeek 余额错误

当前网关是无状态转发层，适合先完成服务边界拆分。正式大范围开放前，应加入用户身份和限流，避免公开接口被滥用。
