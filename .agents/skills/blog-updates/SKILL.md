---
name: blog-updates
description: Configure the three local Codex schedules and GitHub Pages feeds for this independent blog updates starter. Use when initializing the starter or connecting its feeds to a blog.
---

# Blog updates

For setup, open [README](../../../README.md) and [task templates](../../../TASKS.md). Use the repository root as the Codex project.

1. Resolve the GitHub remote to the user's new repository. Use `gh repo view --json nameWithOwner,isTemplate,viewerPermission` and ask for a new repository if the target is the shared template. Use `python3 feedctl.py setup --repo OWNER/REPO` to enable Pages and obtain the branch and site URL. If GitHub CLI sign-in or Pages setup requires user interaction, provide the README steps and resume afterward.
2. Discover the native `list_projects` and `automation_update` tools. Find the project that matches this checkout and a model supported in the user's app. Create the three active standalone project automations in that project with local execution. Use the times in `TASKS.md`. Interpret them in Asia/Shanghai, converting to the scheduler's local wall time when necessary.
3. For each automation, combine the shared and edition-specific prompts in `TASKS.md`. Fill `OWNER/REPO`, `BRANCH`, `SITE_URL`, and the event region when supplied. Check for existing schedules in the same project. Record returned automation IDs in ignored `.blog-updates/automation-ids.json` and use those IDs on later setup runs. If native tools are unavailable, provide the three complete prompts and setup steps for manual entry in Automations.
4. Verify the three feeds and report the first scheduled run separately. For an existing blog, point its components at the versioned JSON URLs. For a standalone preview, the owner can change title and description in `docs/site.json`.
