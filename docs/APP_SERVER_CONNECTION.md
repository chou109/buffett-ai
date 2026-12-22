# App 服务端连接说明

## 目标

iOS App 不保存 DeepSeek Key、数据库密码或任何上游服务凭证。App 只知道一个公开的 HTTPS API 地址。模型 Key 由服务器环境变量管理，研究请求由服务器转发给模型供应商。

当前仓库新增了独立的 `AppBackend/` 网关。它只暴露 iOS App 需要的研究接口，并把请求转发到现有 Website 研究服务。Website 目录和原有部署逻辑保持不变。

## 运行时连接

```text
iOS App
  │ HTTPS 请求
  │ https://api.macmini.blog/api/...
  ▼
AppBackend 网关
  │ 服务器到服务器 HTTPS
  │ https://macmini.blog/api/...
  ▼
Website 研究服务
  │
  └─ DEEPSEEK_API_KEY 仅存在服务器环境变量
```

Apple App Store 不会替 App 代理普通业务请求。用户安装 App 后，App 直接通过互联网访问你配置的 HTTPS 域名。只要域名、证书和服务器接口稳定，模拟器、TestFlight 和 App Store 正式版本使用同一种连接方式。

## 部署步骤

### 1. 准备子域名

例如准备 `api.macmini.blog`，将 DNS 指向 AppBackend 所在服务器。证书由 Nginx、Caddy 或云负载均衡器管理。公网只开放 443，AppBackend 进程只监听本机端口。

### 2. 启动网关

```bash
cd /opt/buffett-ai/AppBackend
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
cp .env.example .env
```

在服务器 `.env` 中填写：

```dotenv
BUFFETT_APP_PUBLIC_HOST=api.macmini.blog
BUFFETT_APP_UPSTREAM_URL=https://macmini.blog
BUFFETT_APP_UPSTREAM_TIMEOUT=180
BUFFETT_APP_PORT=3117
```

启动命令：

```bash
/opt/buffett-ai/AppBackend/.venv/bin/python -m app
```

### 3. 反向代理

```nginx
server {
    listen 443 ssl http2;
    server_name api.macmini.blog;

    # 证书配置由实际服务器环境填写

    location / {
        proxy_pass http://127.0.0.1:3117;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-Proto https;
        proxy_set_header X-Forwarded-For $remote_addr;
        proxy_read_timeout 180s;
        client_max_body_size 21m;
    }
}
```

不要开放 3117，不要把服务器 `.env`、数据库目录或项目目录放入静态网站目录。

### 4. 验证服务

```bash
curl -fsS https://api.macmini.blog/health
curl -fsS https://api.macmini.blog/api/home
```

确认返回成功后，再在 Xcode 的 App 配置中把 `BUFFETT_API_BASE_URL` 改为 `https://api.macmini.blog`，重新构建并测试。新域名还没有部署时，当前工程继续使用 `https://macmini.blog`，不会中断已有连接。

## Key 管理

DeepSeek Key 继续放在现有研究服务的服务器环境变量中：

```dotenv
DEEPSEEK_API_KEY=只填写在服务器，不进入 Git 或 App
```

服务器上的 `Website/backend/language.py` 读取这个变量并向 DeepSeek 发起请求。AppBackend 只转发研究 API 响应，不接收、存储或返回这个 Key。

生产服务器建议：

- `.env` 权限设为 `600`
- 使用普通服务用户运行进程
- 通过系统服务或进程管理器注入环境变量
- 禁止在请求日志中记录 Authorization、Key、用户文件和完整研究内容
- 轮换 Key 时只改服务器配置并重启服务
- 使用密钥管理服务时优先使用密钥管理服务

## App Store 上架后如何连接

1. App 二进制内写入公开 API 地址，例如 `https://api.macmini.blog`。
2. App 启动后访问 `/api/home`，后续研究、问答和上传继续访问同一 HTTPS 域名。
3. iOS 系统不会要求 App Store 为这个接口做额外配置。
4. App Review 会从公网访问该地址，因此接口必须稳定、证书有效、不能依赖局域网或本机 IP。
5. API 发生维护时，服务器应返回明确的 5xx JSON 错误，App 显示可理解的重试提示。
6. API 如果将来增加账号登录，应使用短期用户令牌或登录会话。不要把 DeepSeek Key 作为 App 令牌。

原生 iOS App 不受浏览器 CORS 限制，但服务端仍应做好 Host 校验、限流、上传大小限制、日志脱敏和异常处理。

## 当前边界

AppBackend 当前是无状态转发网关，已经完成 App API 的独立目录和接口白名单。正式大范围开放前，还需要在服务器补充：

- App 用户身份或设备级认证
- 反向代理限流
- AppBackend 到 Website 的服务器间认证
- 上传文件病毒扫描和内容限制
- 监控、告警和备份

这些措施完成后再把 App 的生产地址切换到独立子域名。网站原有 `macmini.blog` 部署逻辑不需要合并或重构。
