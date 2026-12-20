# Buffett AI 巴菲特投资研究院

这是中文研究工具。默认在本机使用，打开 [研究首页](http://127.0.0.1:3107/)，或双击项目目录里的「启动研究院.cmd」。关掉网页后服务仍然运行。需要退出时双击「停止研究院.cmd」，它只停止这个项目启动的站点和数据库，保留共用的 Ollama。

## 线上部署与 DeepSeek V4.1 Flash

上传 `release/BuffettAI-DeepSeek.zip`，按[线上安装说明](deploy/README.md)配置 HTTPS、站点域名和服务器上的 `DEEPSEEK_API_KEY`。线上站点已取消登录，所有访客都能访问共用记录、操作研究功能和消耗模型额度。使用 [DeepSeek 官方模型名](https://api-docs.deepseek.com/zh-cn/) `deepseek-flash`。启用后，追问、附件研读和原文解读会将相关文字发送给 DeepSeek。价格与估值推导继续由服务器计算。没有填写 Key 时，默认的线上配置可以使用规则计算和关键词检索。

重新打包时，先构建前端并启动已有研究数据库，再在项目目录运行 `python -m scripts.package_server`。上传包只带公开档案和研究数据，不带密钥、聊天、自选和用户附件。不要直接将整个开发目录放进网站根目录。

## 从一家公司开始

- 用中文名称、美股代码或 0700.HK、600519.SS、000858.SZ、7203.T 等代码搜索。美股和沪深港目录只用于找代码。点选未载入公司时，程序会联网获取财报、行情和公司简介。缺少适用报表、股数或报价时，报告会列出限制或停止估值。
- [苹果](http://127.0.0.1:3107/#/company/AAPL) 可以用来核查有本人原文的案例。[贵州茅台](http://127.0.0.1:3107/#/company/600519.SS) 展示方法类比。[美团](http://127.0.0.1:3107/#/company/3690.HK) 展示关键字段缺失时的处理。模型结论只回答在当前假设下要不要考虑新买入，不会自动交易，也不评价个人资产配置。
- 报告首页给出判断、价格差距、增长门槛、三至五年发展假设和反证条件。用「按价格试算」检查门槛，再点「恢复收盘价」。切到「估值推演」可改增速、折现率、永续增速、安全边际、维持性开支和模拟价格。「财务数据」「证据来源」提供财报期末、披露日期、原始字段和来源链接。
- 点买入线旁的「看推导」或打开[苹果买入价推导](http://127.0.0.1:3107/#/company/AAPL?tab=derivation)，可从财报原数核对每股基数、增长模型、十年折现明细、终值和安全边际。点击对应股东信年份可核对原文。调整假设后先重新计算，再点「查看基准推导」。新保存的判断包含当时的推导，旧快照保留原有字段，不套用今天的参数。
- 在「追问研究员」中试试“如果股价下跌 30%，判断会改变吗”“未来五年每股现金流不增长呢”“哪些证据会推翻判断”。数字通过独立程序计算。自然语言识别覆盖常见价格和增长情景，复杂假设请在计算器逐项设置。回答区分档案与分析，生成内容仍需复核。
- 「导入财报」可关联公司或独立研读自有或获授权的 PDF、TXT、MD、CSV，单文件最大 20 MB，限可提取文本的 PDF，最多 400 页。可问“只根据附件，关键风险在哪一页”。附件作为问答证据，原始披露金额不被附件覆盖。扫描件需先做 OCR。历史模式不会关联当前导入的文件。
- 「保存判断」会锁定当时的财报、价格、模型、假设和备注。[决策复盘](http://127.0.0.1:3107/#/review) 展示下一财年原始披露后可核对的营收误差。要马上体验复盘，可选苹果 2016-04-28，推演后保存。历史模式按披露日筛选，排除当下训练的模型、最新业务画像和当日之后的档案。行情按当时拆股口径还原，日期粒度为天，没有盘中时间隔离。
- [知识库](http://127.0.0.1:3107/#/library) 可按关键词、年份、发言人筛选，或按季度回看持仓。[学习中心](http://127.0.0.1:3107/#/learning) 展示两类模型的验证结果。营收模型可以回退到基线，原有存档保留。

## 数据来源与边界

截至 2026-12-18，首次建立的本地研究库包括 11,370 段已向量化的材料。已载入 40 个证券代码，对应 38 家公司。目录另含 9,713 条美国证券代码和 8,381 条沪深及香港证券代码，包含不同股类和可能已停止交易的证券，目录数量不能当成可估值公司数量。

| 范围 | 来源和用法 |
| --- | --- |
| 致股东信 | [伯克希尔官方股东信](https://www.berkshirehathaway.com/letters/letters.html) 1977–2024 年和 [RBCPA 历史档案](https://www.rbcpa.com/warren-e-buffett/buffett-letters-1959-present/) 1971–1976 年，共 54 个年度。扫描页注明 OCR。多数信件在缺少准确公开日期时按次年 6 月 30 日才可用于历史检索。 |
| 合伙人时期 | [Tilson 信件汇编](https://assets.empirefinancialresearch.com/uploads/2021/02/Buffett-partnership-letters-1957-70-Tilson.pdf) 共 181 页。1957–1970 年主体和 1971、1973 年清算后续按原页区分，无法确认签名的材料保留汇编标签。 |
| 股东大会与访谈 | [CNBC Buffett Archive](https://buffett.cnbc.com/) 1994–2025 年 64 场会议，按实际日期、章节、时间和发言人索引，分开处理巴菲特与芒格。30 条访谈视频只做主题索引，不把未经分离的对话当作本人原话。未提取到可靠发言人标签的 2026 年大会未纳入本人发言库。 |
| 其他材料 | [股东手册修订版](https://www.berkshirehathaway.com/ownman.pdf)、[2021 年公开说明](https://www.berkshirehathaway.com/news/jun2321.pdf)、[2023](https://www.berkshirehathaway.com/news/nov2123.pdf)、[2024](https://www.berkshirehathaway.com/news/nov2524.pdf)、[2025 年寄语](https://berkshirehathaway.com/news/nov1025.pdf)。修订版手册按采集日使用，避免按 1996 年初版日期错配。 |
| 机构持仓 | [伯克希尔 SEC 申报索引](https://data.sec.gov/submissions/CIK0001067983.json) 对照 [13f.info](https://13f.info/) 的同一申报号，2013 年第四季度至 2026 年第三季度共 52 期。只显示原始 13F-HR 里有代码的股票，不合并修订、期权或保密部分。持仓无法确认某项交易由巴菲特本人决定。 |
| 财报与行情 | 通过 [SEC Company Facts](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) 按原申报号、期间和实际申报日取数。股票代码用 [SEC CIK Mapper](https://github.com/jadchaar/sec-cik-mapper) 和 [巨潮资讯](https://www.cninfo.com.cn/)。[Stock Analysis](https://stockanalysis.com/) 提供业务概况、商标和非美财报快照，[Yahoo Finance](https://finance.yahoo.com/) 提供每日行情、拆股和汇率。源站延迟、缺项、调整和格式变化都可能影响报告。 |

各来源的使用条件和权利归属不变。此版本用于个人本地研究，页面提供短摘录和原文链接。没有接入未授权的非公开材料，也不保证收录网上所有资料。准备公开运营前需要另行处理数据授权、身份验证、用户隔离等事项。

## 估值口径

1. 以经营现金流减去估计的维持性资本开支近似股东盈余。参考 [1986 年股东信](https://www.berkshirehathaway.com/letters/1986.html)。默认扣除全部资本开支。最近十二个月的美股流量由上一财年加本年累计、减上年同期得到。资产负债表按同一申报的期末匹配。每股分母优先取该申报的稀释加权股数，其次采用基本或期末股数，季报分母可能为年初至当期的加权股数。来源字段可逐项查看。
2. 取本期与最多两个间隔充分的旧财年，常态基数等于本期值与这些观测的中位数的均值。换算成每股现金流后做十年折现，假设净借款为零，不额外加回现金或再次扣债。不同股类需留意合并口径。比亚迪 A 股和宁德时代 H 股共用同一发行人另一上市地的合并财报，行情及报价币种各自独立。
3. 默认前五年增速取过去三年实际营收复合增速与下一财年营收预测增速的均值，限制在 −8% 至 15%，作为每股现金流增速的代理。第六至十年线性收敛至永续增速。默认折现率 10%，永续增速 2%。保守和乐观情景分别把增速调整 −3 和 +3 个百分点，同时把折现率调整 +1 和 −1 个百分点。
4. 安全边际 = 1 − 价格 ÷ 基准价值。基准买入线 = 基准价值 ×（1 − 要求的安全边际），向下保留两位小数。默认要求 25% 折价。只有参考价不高于买入线和保守估值、且无待核查风险时，才列为买入候选。反向 DCF 分别计算支撑参考价、以及满足折价要求所需的增长率。参考 [1992 年股东信](https://www.berkshirehathaway.com/letters/1992.html)，所有数值阈值和公式都是本站的研究假设。
5. 普通企业现金流模型不适用于银行、保险等金融资产负债表。数据过旧、现金流非正、亏损或关键输入不足都会暂停报价。非美与其他只有当前快照的来源不能做历史回放，需人工复核。模型不直接预测股价、分红或投资回报。企业发展方向和核查信号由研究假设、已披露指标与原始案例构成，未自动逐项验证分部销量等非标准经营指标。

## 学习机制

- **资料检索**使用英文全文索引、中文关键词、Qwen 向量和一个七类主题分类器。分类器只从巴菲特署名的股东信和会议发言中学习，剔除重复、多主题和无明确关键词的段落。2016 年以前 1,967 段训练，之后 611 段验证。相对主题中心向量基线，分类准确率从 72.18% 提升至 84.29%，各类平均召回率为 82.47%。标签由规则生成，这些数字只衡量与规则标签的一致性。主题模型仅给已经召回的候选段落加权，不改变估值。
- **营收预测**用限定样本中的连续财年数据拟合岭回归。以三年增速、一年增速、增长波动、净利率和经营现金流率为特征。特征和预测为稳定性做截尾，预测上下限为 −15% 和 25%，页面单列未截尾的实际复合增长率。首版有 23 家公司提供 193 个训练样本，训练业绩截至 2022-11-18。验证从 2023-01-01 开始，72 个样本的下一财年营收增速平均绝对误差由 9.99 降至 9.14 个百分点。筛选样本、存续企业和重复验证都有偏差。
- **更新与回退**在刷新样本公司财报时，程序根据新披露重新验证，跨越训练与验证时间界线的样本不参与。营收模型只有较基线和原模型都改善超过 0.02 个百分点才启用。主题识别在资料索引更新后重新评估，要求准确率和各类平均召回率均改善。相同数据重复验证不会制造新版本。历史判断、聊天、上传资料不会被当作公开原文或真实业绩用于训练。
- **本地推理**使用 Ollama 的 qwen3:4b-instruct，向量模型为 qwen3-embedding:0.6b。没有对通用语言模型做全参数微调。缺少模型时保留关键词搜索、估值和规则回答。

## 本机运行与更新

这台电脑已经完成安装，可直接使用启动脚本。网站只监听 127.0.0.1 的 3107 端口，本地 PostgreSQL 使用 55137 端口，Ollama 默认使用 11434。中文安装路径下，Windows 需要一个只指向数据库程序的 ASCII 目录联接。这台电脑上它位于 D 盘根目录的 BuffettAI-PG-62288ef5f2。真实数据和密钥保存在本项目的 data/postgres 和 data/private。不要把它们提交或公开。对话、笔记、选股和文档提取文本保存在 PostgreSQL。需要移动目录或备份时，先双击停止脚本并备份整个 data 目录。

- 单家公司点报告顶部的刷新按钮。首页是本地收盘快照，站点未创建系统定时任务。网络失败时已有快照仍可查看。新资料采集只在执行更新动作时查询相应公开来源。
- 如需批量更新，在项目根目录打开 PowerShell，设置真实的 SEC_USER_AGENT 联系信息后运行以下命令。重新建立知识库只需在确有新增资料时执行单独的档案采集步骤。

```powershell
.\.venv\Scripts\python.exe -m scripts.companies --refresh
.\.venv\Scripts\python.exe -m scripts.holdings
.\.venv\Scripts\python.exe -m backend.learning
```

### 在新环境重建

适用 Windows、PowerShell 7、Python 3.12、Node.js 22 和已启动的 Ollama。下列命令在项目根目录执行。首次采集依赖外网、数据源可用性和相应使用权限。SEC_USER_AGENT 应包含应用名称和实际联系邮箱。只在明确配置外部 PostgreSQL 时设置 DATABASE_URL，并确保目标是专用库且支持 pgvector。

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
ollama pull qwen3:4b-instruct
ollama pull qwen3-embedding:0.6b
.\.venv\Scripts\python.exe -m scripts.collect
.\.venv\Scripts\python.exe -m scripts.meetings
.\.venv\Scripts\python.exe -m scripts.extra
.\.venv\Scripts\python.exe -m scripts.index all
.\.venv\Scripts\python.exe -m scripts.holdings
.\.venv\Scripts\python.exe -m backend.profiles
.\.venv\Scripts\python.exe -m scripts.companies
.\.venv\Scripts\python.exe -m backend.learning
npm --prefix frontend ci
npm --prefix frontend run build
pwsh.exe -NoProfile -File .\start.ps1
```

前端是 Next.js、React 和 Tailwind 的静态导出。FastAPI 在同一地址提供页面和接口。前端修改后重新构建，后端修改后重启服务。插画生成方式与提示词见 [插画记录](docs/illustration.md)。标题字体许可见 [OFL](frontend/public/OFL.txt)。

### 验收

```powershell
.\.venv\Scripts\python.exe -m pytest -q backend/tests
.\.venv\Scripts\python.exe -m scripts.flow_test flows layout dropdown
```

测试使用初始化好的本地档案库、2026-12-18 建立的财报样本和本机 Chrome。接口与浏览器测试的访客记录、模型切换、笔记和上传文件写入 PostgreSQL 临时表，浏览器测试端口是 3117。实际模型问答测试需要本地 Ollama。部分断言针对本次数据快照，后续财报更新时先复核变化，再更新相应断言。
