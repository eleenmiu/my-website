# 官网 GEO 改造交付清单

目标域名：`https://www.hzshkq.com`。本次改动保留现有首页与正畸页主要布局、图片、上传预览和预约流程，新增可直接抓取的静态页面。静态 GEO 页面已发布到 GitHub Pages。

## 已完成的修改

### 微信公众号文章归档（当前已迁移 3 篇）

| 范围 | 文件与结果 |
| --- | --- |
| 文章页面 | `2026-12-17-angelalign-ceo-forum.html`：迁移你提供的《深惠口腔团队走进时代天使第三届 CEO 论坛》，保留公众号正文中的颜色、间距、卡片、表格、图片和文案结构。 |
| 文章素材 | `content/wechat-articles/2026-12-17-angelalign-ceo-forum.html` 保存原文版式片段，10 张公众号配图保存到 `assets/images/wechat/2026/`，页面使用本地图片。 |
| 第二篇文章 | `2026-12-12-zhangminling-japan-study.html`：迁移《深惠口腔张敏玲院长赴日研修：13天斩获双料国际高级证书，把世界前沿技术带回惠州！》，保留原文版式，分类为“医生研修”，17 张配图保存到官网本地素材。 |
| 第三篇文章 | `2026-08-28-zhangminling-huiyang-chamber.html`：根据用户提供的正文与 8 张配图，整理《祝贺！惠阳深惠口腔张敏玲院长荣任惠阳区工商联（总商会）新一届执委》，分类为“机构资讯”，按大会日期 `2026-08-28` 归档。公众号发布日期及原文链接尚待核实，页面未将大会日期标为公众号发布时间，也未虚构原文链接。 |
| 文章归档 | `wechat-articles.html` 提供按标题/摘要/关键词搜索、分类筛选和年份筛选，文章按文章日期倒序展示。 |
| 文章清单 | `wechat-articles.json` 保存标题、文章日期、日期类型、分类、关键词、来源账号和原文链接，后续文章可按同一格式追加。 |
| 首页最新资讯封面 | 首页首张“最新资讯”卡片使用精选文章的封面图并直链对应文章。发布或导入更新日期较新的文章时，`tools/import_wechat_export.py` 会将其设为精选文章，`tools/build_wechat.py` 会同步首页图片、标题替代文本和跳转链接。 |
| 生成维护 | `tools/build_wechat.py` 生成归档页和文章页，`npm run build:geo` 已串联 GEO 页面与公众号文章生成。 |
| 批量导入 | `tools/import_wechat_export.py` 可一次读取 HTML 文件夹或 ZIP，提取文章内容/元信息，下载并本地化配图，按现有 source URL 去重并写入归档清单。 |

当前已确认的公众号账号为“惠州深惠口腔”。微信公众号历史消息页要求在微信客户端打开，网页端不能直接列出全部历史文章，因此目前归档 2 篇，不能据此视为全部文章迁移完成。

2026-12-19 复核公众号后台：发表记录页只有文章列表，没有全量 HTML/ZIP 导出入口。Codex 内嵌浏览器的登录会话未共享给本地脚本；匿名访问文章页面会触发微信验证页，因此目前不能从本地直接批抓全部正文。仍需取得一次性 HTML 文件包，或可供批处理的文章正文文件。批量导入命令为：

```bash
npm run import:wechat -- /path/to/wechat-articles.zip
npm run build:geo
npm run test:geo
```

也可以把所有 HTML 放在一个目录，并将目录路径传给 `import:wechat`。导入后再把文章、内容片段和新下载图片推送到 GitHub Pages。

2026-12-19，两篇文章及归档页已发布到 GitHub Pages，当前构建提交 `83310be7ff1ea6d34083465bac318df013d18bcf`，构建状态 `built`。两篇文章页、归档页、检索脚本/样式、manifest、站点地图和第二篇首尾本地图片均返回 HTTP 200。第三篇文章现已加入本地工作区并通过 GEO 检查，待发布后再核验线上构建及页面/图片 HTTP 状态。

| 范围 | 文件与结果 |
| --- | --- |
| 首页基础修复 | `index.html`：移除原型标题、参考站说明、后台实现文案；补充 title、description、canonical、Open Graph 和 JSON-LD；主导航与诊疗卡片链接到详情页，原有区块锚点保留。 |
| 正畸页 | `orthodontics.html`：补充元信息、面包屑、机构与服务 JSON-LD、公共页脚、医生详情链接；保留上传、报告切换、预览和预约；增加优惠券规则待补充说明。 |
| 诊疗架构 | 新增 `services.html`、`implants.html`、`restorative.html`、`general-dentistry.html`、`pediatric-dentistry.html`；正畸详情继续使用原 `orthodontics.html`。 |
| 医生与院区 | 新增 `doctors.html`、`locations.html`，分别整理原官网 9 位医生介绍，以及原有地址、电话和地图导航。没有增造医生资历、院区或联系方式。 |
| 常见问题 | 新增 `faq.html`，包含 6 个可直接抓取的问答，`FAQPage` 标记与页面文字一致；使用原生 `details/summary`。 |
| 抓取文件 | 新增根目录 `robots.txt`、`sitemap.xml`、`llms.txt`；站点地图覆盖 10 个公开页面，未编造更新时间；允许搜索与 AI 爬虫抓取公开内容。 |
| 结构化数据 | 使用 `Dentist`、`WebSite`、`WebPage`、`CollectionPage`、`Service`、`ItemList`、`Person`、`BreadcrumbList`、`FAQPage`。机构、地址、电话等均有可见文本对应。没有添加评分、虚构评论、价格、营业时间或资质。个体医生使用 `Person`；Schema.org 的 `Physician` 表示医疗经营实体，不用于代替个人资质证明。 |
| 样式与语义 | 新增 `geo.css`，仅补充新增页面和导航样式，不重写原 `styles.css`；补充页面主标题、语义化文章、地址、面包屑与可访问跳转。 |
| HTTP 链接 | 页面/自有脚本中的网络链接使用 HTTPS 或相对路径。预约 API 使用同源相对路径；本地需通过 HTTP 服务打开，不能直接双击 HTML 提交预约。SVG 与 sitemap 的 `http://` 是标准 XML 命名空间标识，不是网络链接，保留原值以避免破坏图标和站点地图。 |
| 内部入口 | `admin.html` 有独立元信息且设为 `noindex, nofollow`，不放入 sitemap 或 llms。robots 限制后台、API、数据等内部路径抓取。 |
| CRM 文件服务 | `crm-server.js` 为 txt/xml 返回正确 Content-Type；静态访问改为公开文件白名单，拒绝读取 `.env`、`.git`、客资文件和服务器源码；取消启动时输出登录密码。原有登录与 API 流程保留。 |
| 后续维护 | `site-content.json` 保存新增页面共用内容；`tools/build_geo.py` 生成静态页面、元信息和抓取文件；`tools/check_geo.py` 校验生成结果；`tools/smoke_geo.cjs` 提供可选浏览器回归。 |

仓库原先已有未提交修改。本次仅提交并推送官网页面、抓取文件、GEO 生成源及必要配置，共 22 个文件，提交为 `7572b8f`。CRM 后台、服务器代码、运维文档、`.env.example` 和临时文件仍留在本地工作区，未发布。

## 需要机构核实补充的字段

| 字段 | 当前处理 | 需要补充的依据 |
| --- | --- | --- |
| 机构执业登记全称、登记信息、成立时间、连锁/院区关系 | 使用原品牌名；不推断登记名称；页面注明 TODO | 医疗机构登记材料与可公开内容 |
| 原有地址 `广东省惠州市惠阳区淡水街道开城大道南138-1号`、电话 `0752-3393888` | 沿用原 `index.html`；来源说明和到院前确认提示已添加 | 确认目前仍有效、与登记机构的关系；如有变化请同步修改 |
| 营业时间、出诊时间、预约响应时限、停车与无障碍信息 | TODO；不在 JSON-LD 中推断 | 当前有效的机构安排 |
| 9 位医生当前职务、资质、注册机构、专业方向、排班 | 姓名及介绍沿用原页面；每位医生标注资质/注册机构/排班 TODO；陈磊原“职业医师”错误表述改为“口腔医生”，未擅自改为“执业医师” | 机构审核过且可公开的医生资料 |
| 医生学历、从业年限、设备来源与消毒承诺 | 未沿用首页无依据的“硕博团队”“十年以上”“全线进口”等强宣传 | 对应有效证明或审核后的准确表述 |
| 服务年限、诊疗流程数量、累计服务人次、种植量、正畸案例数 | 原“5年/30+/24h/120万/6.8万/3.6万”等改为 TODO，保留版式 | 统计时间范围、口径、来源与机构确认 |
| 种植、修复、综合、儿童项目的具体范围、材料、适用条件、收费明细和复诊安排 | 各详情页 TODO；不发布自拟价格 | 审核通过的服务清单和价目表 |
| 1000 元正畸优惠券有效期、适用项目、抵扣门槛、叠加规则 | 保留原活动与领取交互，明确规则 TODO；未写入 `Offer` 价格标记 | 当前正式活动规则 |
| 可公开的案例与资讯 | 不增加未核实的案例、患者信息或疗效承诺 | 已获授权且经审核的内容 |

TODO 必须在确认后再替换；不能为了“填满”结构化数据自行补造事实。结构化数据沿用已有联系方式并不代表已通过外部真实性认证。

## 验证结果

- 10 个公开页面及后台：标题、description、canonical、JSON-LD 可解析，公开页面标题/描述唯一。
- 所有站内链接和锚点、FAQ 与结构化数据文字一致性、robots 规则、sitemap/llms 页面覆盖检查通过。
- 浏览器：11 个页面可打开，图片正常加载；1440px 桌面及 390px 手机抽查无横向溢出，无脚本错误。
- 首页顶部、主视觉、咨询栏、诊疗卡片网格、医生区 5 个区域的尺寸与修改前一致。
- 首页咨询主题切换/提交，正畸手机号与照片校验、照片上传、报告切换、本地预览及预约提交，FAQ 展开均通过。
- 隔离 CRM 服务的登录与线索读取正常；抓取文件返回 200 和正确 Content-Type；私有文件读取返回 403。
- 测试数据与截图保存在系统临时目录，未写入真实客资；未调用外部付费 AI 服务。
- 验证生成器重复运行不会继续改变生成结果；`node --check` 与 `git diff --check` 通过。
- 线上 GitHub Pages 构建状态为 `built`，构建提交 `7572b8f1b3cb8a567381a3ea02035d54c58a50d3`。首页、9 个其他公开 HTML 页面、`robots.txt`、`sitemap.xml`、`llms.txt`、`geo.css`、`script.js` 和 `styles.css` 均返回 HTTP 200；线上首页 title/canonical、FAQ 页面 `FAQPage` JSON-LD 已核验。

## 维护命令

需要 Node.js，以及可正常使用标准库的 Python 3：

```bash
npm run build:geo
npm run test:geo
npm start
```

浏览器回归额外需要 Playwright 和 Chrome；在可解析 `playwright` 模块的环境执行：

```bash
node tools/smoke_geo.cjs
```

新增页面为生成文件，先编辑 `site-content.json` 或 `tools/build_geo.py`，再生成。首页和正畸页正文直接编辑相应 HTML，公共元信息由生成器维护。现有首页重复展示的医生资料/联系方式也需同步核对。

## 上线事项与限制

1. 发布全部 HTML、`styles.css`、`geo.css`、`script.js`、`assets/` 和三个抓取文件。`CNAME` 仍为 `www.hzshkq.com`。
2. GitHub Pages 双域名 HTTPS 已配置完成。证书覆盖 `hzshkq.com` 与 `www.hzshkq.com`，有效期至 2027-03-18，`Enforce HTTPS` 已启用，四项线上跳转和证书验收通过。后续证书续期由 GitHub Pages 管理，DNS 配置持续有效即可。
3. GitHub Pages 只提供静态文件，不能运行现有 `/api/leads` 与 `/api/smile-report`。本次只发布静态 GEO 页面，未部署或更换 Node 后台。2026-12-19 线上 `/api/health` 实测返回 GitHub Pages 404，因此预约提交和 CRM API 仍需部署到同源 HTTPS 服务或配置可用的反向代理后才能工作。
4. robots 是抓取约定，不能作为鉴权。本次服务器白名单只对 Node 服务生效；部署包中也不要包含 `.env`、`.git`、真实 `data/` 等私有内容。
5. `llms.txt` 是内容发现的辅助入口，不保证 AI 平台会采纳；允许抓取和添加 Schema 不代表保证收录、富结果或推荐排名。
