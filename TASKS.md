# 三条 Codex 自动化

为每条任务复制通用提示词和相应栏目。把 `OWNER/REPO`、`BRANCH` 和 `SITE_URL` 替换为 `python3 feedctl.py setup` 输出的仓库、默认分支和 HTTPS 站点地址。定时表采用北京时间。

| 任务 | 时间 | 栏目参数 |
| --- | --- | --- |
| 行业新闻 | 06:30 | `industry` |
| 活动搜寻 | 06:50 | `events` |
| 每日蒸馏 | 18:00 | `distillation` |

## 通用提示词

用当前北京时间生成内容。在 `OWNER/REPO` 的 `BRANCH` 上读取本栏目 JSON，了解上期范围。阅读每个候选的公开原文并核验关键事实。根据本次实际核验内容，在 `.blog-updates/` 中保存带日期和栏目名的 Markdown 与 JSON。JSON 用 `updatedAt` 记录真实生成时刻，包含 `+08:00` 偏移。

将下列命令中的 `EDITION` 换成本栏参数，`BATCH` 换成实际 JSON 文件路径。校验通过后才发布。

```bash
python3 feedctl.py validate EDITION BATCH
python3 feedctl.py publish EDITION BATCH --repo OWNER/REPO --branch BRANCH
python3 feedctl.py verify EDITION BATCH --site-url SITE_URL
```

发布返回 `committed` 时，等 Pages 构建完成后运行验证。返回 `unchanged` 时记录没有新版本。部署中断则留下提交和当前状态。用日期、栏目和提交号记录每轮结果。Markdown 和草稿保存在本地。

## 行业新闻

收集最近一天的官方产品公告、开源版本、云平台和行业动态。按重要性排序，每次至少 5 条。如果扩大一手来源后仍不足，可使用近期尚未收录的内容，注明实际公布日期。最终不足 5 条时沿用上期和原日期。

JSON 使用 `news` 数组。每条含 `title`、`url`、`source`、`summaryZh`、`summaryEn`、`whyItMattersZh`、`tags`。来源 URL 在同一期内唯一。`tags` 最多 4 项。

## 活动搜寻

搜集目标城市和线上未来 30 天的技术活动。默认区域为本地城市与线上，实际检索区域由站点所有者指定。优先核验主办方、社区、高校与会议原文。没有核验到明确活动时，区分搜索失败和确实无活动。搜索失败则保留上期。确实无合格活动时可发布空列表。

JSON 使用 `events` 数组。每条含 `title`、`city`、`location`、`organizer`、`summary`、`sourceUrl`、`registrationUrl`、`startAt`。没有可核验的报名入口填 `null`，日期明确而时间未公布时用 `YYYY-MM-DD`。可确认时间时用带时区的 ISO 日期时间。同一来源页面的多场活动可使用可区分的官方链接或合并为系列活动。

## 每日蒸馏

核对新论文、工程博客、开源文档和项目说明，围绕 Agent 工程、检索、评估与推理部署选择至少 5 条有实践价值的内容。摘要区分事实、作者报告和工程判断。格式、排序、证据与不足 5 条时的处理规则参照行业新闻。
