# 11. Integrations not yet validated

<!-- nav -->
[← 10. Reference](10-reference.md) · [Manual index](README.md)
<!-- /nav -->

These parts of the plugin exist and its tests check them against simulated
services (the trackers' APIs, GitLab's pipeline schema, Codex's sandbox and
rules), but they have not been used yet in a real project. Expect them to
work as this manual describes, and report anything that does not.

| Integration | What exists | Where it is described |
|---|---|---|
| **GitLab** | the issue tracker, and the CI: the agent jobs, the split jobs, `spec-sync`, the project's CI with the vulnerability checks and the publish job, the pipeline starter of dispatch | [6. Scenario: remote repository](06-scenario-remote.md#gitlab) |
| **Jira** (Cloud and Data Center) | the issue tracker: milestones as versions, issues and sub-tasks, "blocks" links, labels, comments; `create-issues`, `split-issue`, `dispatch` and `spec-sync` on it | [10. Reference](10-reference.md#configuration) |
| **Linear** | the issue tracker: project milestones, issues and sub-issues, "blocked by" relations, labels, comments; the same scripts | [10. Reference](10-reference.md#configuration) |
| **Redmine** | the issue tracker: versions, issues and subtasks, "blocks" relations, statuses for started and on hold; the same scripts | [10. Reference](10-reference.md#configuration) |
| **Codex** | the roles on Codex, locally and in GitHub Actions (the `codex` and `codex-pr` jobs) or GitLab CI | [5. Scenario: local](05-scenario-local.md#with-codex), [6. Scenario: remote repository](06-scenario-remote.md#start-a-task) |

---

<!-- nav -->
[← 10. Reference](10-reference.md) · [Manual index](README.md)
<!-- /nav -->
