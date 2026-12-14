# 博客日更模板

自动更新技术蒸馏、行业新闻和活动。自带可独立部署的「技术剪报」页面，三个 JSON feed 也可以直接接入已有博客。首页两栏各有五条虚构演示内容，活动区有三个示例。接口用 `demo: true` 区分样例数据，首期真实批次会按栏目替换示例。

## 一. 启用自己的更新

1. 在 GitHub 选择 **Use this template → Create a new repository**。克隆新仓库，用 Codex 桌面版打开。准备 Python 3.11 或以上、Git、`curl` 和已登录的 GitHub CLI。
2. 在对话中发送 `$blog-updates 初始化这个模板的站点和三条定时任务`。
3. 按提示完成 GitHub 授权。用输出的站点地址打开演示页，并在 Codex 的 Automations 检查三个下次运行时间。任务使用当前项目的本机环境。把 `docs/site.json` 的标题和描述改成自己的名称即可。

手动接入时，运行 `python3 feedctl.py setup`。该命令会配置 GitHub Pages 从默认分支的 `/docs` 部署。若账号需要在网页授权，到 **Settings → Pages → Deploy from a branch** 选择默认分支和 `/docs`。接着在 Codex 的 Automations 按[三条任务模板](TASKS.md)创建任务。飞书与 Server 酱为可选通知渠道，可在自己的项目里配置 [通知工具包](https://github.com/helloLeila/codex-feishu-automation-kit)。

本地预览使用 `python3 -m http.server 8000 --bind 127.0.0.1 --directory docs`。

## 二. 接入已有博客

把以下路径拼到自己的 Pages 地址后面。浏览器和构建脚本都可以读取，无需给博客访问者配置密钥。项目站点地址应包含仓库名。

| 路径 | 数据字段 |
| --- | --- |
| `/feeds/v1/distillation.json` | `news`，每日蒸馏 |
| `/feeds/v1/industry.json` | `news`，行业新闻 |
| `/feeds/v1/events.json` | `events`，近期活动 |

```js
const response = await fetch(`${siteUrl}/feeds/v1/industry.json`);
if (!response.ok) throw new Error(`Feed HTTP ${response.status}`);
const { demo, updatedAt, news } = await response.json();
const cards = news.slice(0, 5);
```

按 `title`、`summaryZh`、`source` 和 `url` 渲染卡片。在 `demo` 为真时标记演示数据或隐藏该栏目。发布后用 `updatedAt` 显示实际批次时间。活动字段及发布命令见[任务模板](TASKS.md)。

## 三. 发布机制

Codex 生成批次后，`feedctl.py` 校验时间、数量、结构和重复来源，将白名单字段提交到目标 GitHub 仓库。GitHub Pages 随提交更新静态页面和 JSON。`feedctl.py verify` 核对线上批次全文。调试时可先执行 `python3 -m unittest discover -s tests` 和 `python3 feedctl.py --help`。
