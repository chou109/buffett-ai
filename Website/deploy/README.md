# Buffett AI 线上公开版

此包包含已构建的网页、Python 后端、公司数据和公开档案的检索数据。所有访客均可免登录访问共用记录、上传资料、修改自选、操作学习中心并使用已配置的 DeepSeek 额度。原有 BUFFETT_SITE_PASSWORD 设置会被忽略。只导入可以公开的材料。资料授权仍归原来源，站点不提供多用户隔离。

## 1. 填写服务器配置

使用普通 Linux 用户将压缩包解压到独立目录，例如 `/opt/buffett-ai`。这个目录、压缩包和 `.env` 都不要放在 Web 静态目录。网页由后端提供，域名只做反向代理。

```bash
cd /opt/buffett-ai
cp -n .env.example .env
chmod 600 .env
```

用服务器编辑器打开 `.env`。保留等号左侧名称，每行填一个值。若进程管理器已设置同名环境变量，优先使用进程值。

| 名称 | 填写内容 |
| --- | --- |
| DEEPSEEK_API_KEY | 你自己的 [DeepSeek API Key](https://platform.deepseek.com/api_keys)。留空时不调用 DeepSeek。 |
| BUFFETT_PUBLIC_HOST | 仅填域名，例如 research.example.com，不加 https、端口或路径。 |
| DATABASE_URL | 通常留空。使用外部 PostgreSQL 时填写专用数据库连接串，需预装 pgvector 并允许创建所需表。 |

## 2. 安装并初始化

推荐 Ubuntu 24.04 x86-64、Python 3.12 和 venv。服务用户需要项目目录的读写权限。随包的 PostgreSQL 不能以 root 运行。无需安装 Node.js 或 Ollama。

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m deploy.prepare
.venv/bin/python -m backend.app
```

初始化将档案写入空知识库，建立财报模型并计算档案主题。已有资料不会被覆盖。内置数据库只监听 127.0.0.1，默认端口 55137。使用宝塔或其他进程管理器时，设置工作目录为解压目录，使用普通用户和虚拟环境下的 Python，启动命令为 `/opt/buffett-ai/.venv/bin/python -m backend.app`，进程数为 1。先结束手动测试进程再交由进程管理器启动。

## 3. 域名和访问保护

为域名配置有效证书和强制 HTTPS。将整个站点反向代理到 `http://127.0.0.1:3107`，保留原始 Host，不要开放 3107 或数据库端口。Nginx 的 HTTPS 站点可用以下配置替换对应的 location，避免把项目目录、配置和数据库文件直接公开。

```nginx
location / {
    proxy_pass http://127.0.0.1:3107;
    proxy_set_header Host $host;
    proxy_set_header X-Forwarded-Proto $scheme;
    proxy_set_header X-Forwarded-For $remote_addr;
    proxy_read_timeout 180s;
    client_max_body_size 21m;
}
```

使用无痕窗口访问域名，应直接进入研究首页。若返回 Invalid host header，检查域名与 Host 转发是否一致。

## 4. 验证 DeepSeek

在右上角「研究设置」点击「测试连接」。测试只读取模型列表，说明密钥可认证且列表包含 `deepseek-flash`，不能证明有足够余额。再到公司页追问“这家公司的护城河可能从哪里被打破？”，查看答案下方是否标有 DeepSeek V4.1 Flash。真实生成由 DeepSeek 计费。修改密钥后重启后端。

公司追问、资料研读和原文解读通过 [DeepSeek 官方对话接口](https://api-docs.deepseek.com/zh-cn/) 调用 `deepseek-flash`，模型别名会跟随供应商更新。服务器会发送必要的提问、最近上下文、相关档案及选中附件的文字摘录。请只导入有权处理的材料。估值、估值参考价和按公式推导的回答留在服务器计算。没有 Ollama 时使用关键词、原文匹配与档案主题检索，DeepSeek 不负责计算向量。

## 数据维护

首次进入某家公司的当日研究页时，服务器会核对财务数据、行情、公告、管理层指引和行业样本。普通结果在同日内复用 6 小时，主要数据未取得时通常 15 分钟后重试。点击公司标题右侧的刷新按钮可主动核对，同一公司 30 秒内会合并请求。首页沿用已收集的快照，历史推演和已保存的判断不会引入新的联网材料。

联网采集不调用付费模型。搜索词或证券代码会按需传给公开数据来源。确认服务器能通过 HTTPS 访问 SEC、巨潮资讯、港交所、Stock Analysis、东方财富和 Yahoo Finance。访问 SEC 时可在 `.env` 中设置 `SEC_USER_AGENT`，填入真实站点名称和运营联系邮箱。来源受限、报告格式变化或没有可核实的指引时，请查看页面列出的数据缺口。第三方文件索引与发行人原件分开展示，不要将指引当作已实现业绩。

运行用户需要能写入 `data/cache`、`data/companies`、`data/profiles` 和 `data/research`。更新部署前备份服务器的 `.env` 与 `data`，尤其是 `data/postgres` 和 `data/private`。请用 PostgreSQL 的一致性备份或停库后复制，使用外部数据库时单独备份该库。不要把新包直接覆盖到个人数据库和配置上。

### 通用公司研究的覆盖边界

搜索框接收公司名称或证券代码后，按当前上市证券动态查找发行人资料。系统会先识别交易市场，再按可取得的公开来源核对最新定期报告、业绩公告、管理层交流、公司指引、行业样本、历史估值倍数和行情。美股及多数海外市场优先使用 SEC、交易所公告和公开财报索引，中国内地与港股会按证券代码补查巨潮资讯、港交所及公开行情资料。跨市场同一发行人的公告只用于补充披露，价格、股数和估值仍按用户选中的上市证券计算。

行业模型按抓到的公司分类切换。银行、保险、证券、地产信托等公司不会套用工业企业的自由现金流折现，也不会输出虚假的目标价。最新资料不足、发行人或上市证券无法核实、股本发生变化，或行业分类仍不明确时，页面会显示缺口并暂缓估值。历史估值倍数只是同一证券的描述性对照，不能直接当作目标价。

采集结果按公司和日期缓存，普通同日研究通常复用 6 小时。它不依赖预先维护的公司白名单，首次输入的新公司会走同一套动态检索流程。公开来源可能限流、改版或缺少管理层量化指引，页面列出的来源日期和数据缺口应作为最终核对依据。本站的学习模块只调整已有历史样本的参数，不会把新公司的资料伪装成巴菲特本人意见，也不会替代人工复核。
