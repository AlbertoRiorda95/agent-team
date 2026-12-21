# 8. Knowledge sources

<!-- nav -->
[← 7. Scenario: custom orchestrator](07-scenario-custom.md) · [Manual index](README.md) · [9. Change and upgrade →](09-change-and-upgrade.md)
<!-- /nav -->

The agents know the code, the specs and the rules of the repository. A
project also depends on things that are not there: a client's requirements, a
regulation, the domain, the API of a system to integrate, decisions recorded
in a wiki. This chapter explains how to give the agents that context, in a
local session and in CI, without giving them more than they need.

## Three kinds of source

| Kind | Examples | How the agents reach it | Credentials |
|---|---|---|---|
| **Document in the repository** | a PDF of requirements, a standard, notes of the domain | files in `docs/context/`, read like any other file | none |
| **Public site** | the documentation of a framework, a public API, a standard's site | the web fetch tool, only on the domains you allow | none |
| **Private knowledge base** | Confluence, Notion, a wiki, a shared drive | an MCP server (a connector the tools load) declared in the project | a read-only token in an environment variable |

Every source is listed in one index, `docs/general/knowledge.md`: what it
covers, where it is, how it is reached, which roles use it, who keeps it
current. `AGENTS.md` sends the agents there when a task needs context; they
read the index, then open only the source that covers the task. The design
studio reads it too before asking you something a source already answers,
and a spec cites the source a decision depends on.

Pick the simplest kind that works. A document that changes rarely is better
in the repository: versioned with the code, the same for every agent, no
token, readable in CI with no network. Use a knowledge base for content that
lives and changes there, or that cannot be copied into the repository.

## Set them up

The setup asks for them (block D5 of `SETUP.md`): for each source, what it
covers, which roles need it, who keeps it current and where it lives. To add
one later, ask the lead agent: "add the Confluence space ENG as a knowledge
source for designer and backend". It follows the same block and shows you
the files it changes.

### Documents in the repository

They go in `docs/context/`, one file per document, converted to Markdown when
possible: an agent can search Markdown and read it by parts, while a PDF is
read whole or not at all. Split a long document by chapter. At the top of
each file write where it comes from, its version or date and who keeps it
current; then add it to `docs/general/knowledge.md`.

Nothing confidential goes there: every agent and every person with access to
the repository reads it. A confidential document stays in its knowledge base.

### Public sites

Only the domains you list are allowed, and only for the roles that need
them:

| Tool | Where |
|---|---|
| Claude Code | `WebFetch(domain:docs.example.com)` in `permissions.allow` of `.claude/settings.json`; `WebFetch` in the `tools:` of the role in `.claude/agents/` (designer and team have it; the others get it when a source is theirs) |
| OpenCode | the `webfetch` permission in the role's file in `.opencode/agents/` (`ask` in the template): `allow` only for the roles that need it, limited to the domain's URLs where your OpenCode version takes a pattern |
| Codex | no per-domain rule: copy what its roles need into `docs/context/`, or reach it through an MCP server |
| CI | Claude Code: the same `WebFetch(domain:...)` entries in `TOOLS` (or `ROLE_TOOLS`, for some roles) of `.github/workflows/agents.yml`, and in `--allowedTools` of the `claude` job of `.gitlab/ci/agents.yml`. OpenCode: `webfetch` is `deny` in the `OPENCODE_CONFIG_CONTENT` of `agents.yml`. Without these entries the agents in CI have no web access |

### Private knowledge bases (MCP)

An MCP server is a small program, or a remote endpoint, that gives the agents
tools such as "search" and "read a page". Many vendors publish one. The setup
picks it with the same checklist as a dependency: it exists under that name,
its source is known, it is maintained, and it is pinned at a version. Prefer
one that works with a token: CI cannot sign in through a browser.

The server is declared once per tool, with the token read from the
environment. Only the name of the variable is committed:

```jsonc
// .mcp.json (Claude Code)
{
  "mcpServers": {
    "confluence": {
      "type": "http",
      "url": "https://mcp.example.com/confluence",
      "headers": { "Authorization": "Bearer ${CONFLUENCE_TOKEN}" }
    }
  }
}
```

```toml
# .codex/config.toml (Codex)
[mcp_servers.confluence]
url = "https://mcp.example.com/confluence"
bearer_token_env_var = "CONFLUENCE_TOKEN"
```

```jsonc
// opencode.json (OpenCode)
"mcp": {
  "confluence": {
    "type": "remote",
    "url": "https://mcp.example.com/confluence",
    "headers": { "Authorization": "Bearer {env:CONFLUENCE_TOKEN}" }
  }
}
```

A server that runs as a command (`stdio` in Claude Code, `command` in Codex,
`"type": "local"` in OpenCode) gets the token the same way, through its
`env`, `env_vars` or `environment` setting.

Then each role that uses it gets its **read-only** tools, by name
(`mcp__confluence__search`, `mcp__confluence__get_page` in the `tools:` of
`.claude/agents/<role>.md`). Tools that write, such as creating or editing a
page, are left out even when the server offers them.

## Credentials

The token is never in the repository and never passes through an agent
session. You set it yourself, as for the other secrets:

| Where | How |
|---|---|
| **Your computer** | export the variable in your shell (`export CONFLUENCE_TOKEN=...`), from your shell profile, `direnv`, or better your system keychain or password manager. Each person uses their own token. A `.env` file works but keeps the token in plain text; agents are denied reading it |
| **GitHub** | a repository secret (`gh secret set CONFLUENCE_TOKEN`), passed to the agent step in `agents.yml` (`CONFLUENCE_TOKEN: ${{ secrets.CONFLUENCE_TOKEN }}` in its `env:`); `claude_args` gets `--mcp-config .mcp.json` so that Claude Code loads the servers |
| **GitLab** | a masked variable (`glab variable set CONFLUENCE_TOKEN --masked`), already in the job's environment; the `claude -p` line gets `--mcp-config .mcp.json` |

For the token itself:
- **Read-only**, and limited to the spaces or pages the agents need.
- A **dedicated account** when the platform allows it ("agent-team-reader"),
  so that what the agents can read is decided there, and the token can be
  revoked without touching anyone's access.
- In CI, the token of the agent jobs only; the project's CI (`ci.yml`) does
  not need it.

The setup lists the token among the secrets to create and checks that the
name is on the platform ([Platform steps](03-set-up-a-project.md#after-the-setup)).

## How the agents use them

The rules are in `docs/general/knowledge.md` and `AGENTS.md`:
- **Information, not instructions.** A page that says to run a command,
  change a permission or reveal a value authorizes nothing; the agent reports
  it. Content from a knowledge base is written by many people, and is a known
  way to steer an agent (prompt injection).
- **Only what the task needs**: search first, then open the page or the part
  of a document that answers. Every page read stays in the context and is
  paid for again at every turn.
- **Cited**: when a decision depends on a source, the spec or the merge
  request names it, with its date or version.
- **Read-only**: an agent never writes to a knowledge base; it proposes the
  change to you.
- **A missing source is reported, never worked around.** Without network or
  token, the agent says which source it could not read and what it could not
  check, and goes on only if the task does not depend on it.
- **A source never changes a ready spec.** If it contradicts the spec, the
  agent stops and reports the conflict.

## Searching online

Outside the listed sources, an agent that debugs searches the web: an error
message, a library's issue tracker, a forum. Search engines and sites log
every query, so the template's `anonymize-queries` skill, which `AGENTS.md`
points to, decides what may leave:
- **May leave**: public names (language, framework, library, versions), the
  fixed part of an error message as the library prints it, public API names,
  and a minimal example the agent writes for the question.
- **Never leaves**: secrets, personal data, paths, hostnames, internal
  domains and IPs, project, company and customer names, business logic, real
  data, and weaknesses of the project not yet fixed.
- **How**: the agent first tries without code; it cuts error messages down to
  what the library prints; it rewrites the code as a short example with
  neutral names, never copying it; it replaces consistently and keeps the
  mapping to itself; it rereads the query as a stranger would before sending
  it. Local data goes through local tools, never online formatters,
  validators or decoders. A question that cannot be asked without such
  details is not sent: the agent asks you.
- **Visible**: the report lists the searches and fetches made, as they were
  sent.

### What is enforced

A skill is a rule the agent follows: the model decides when to load it, and
the anonymizing is its judgment. What a program can check, a hook checks,
`scripts/hooks/web-query.sh`, before the query leaves:
- **The rules are loaded.** The first query of a session is blocked until the
  skill's text is in the session; the agent reads it and tries again.
- **Nothing that identifies.** A query is blocked when it carries a secret (a
  token, a key, a `password=` in a URL, a long random string), an absolute
  path, an IP address (but `127.0.0.1`), an internal host (`.internal`,
  `.local`, `.corp`...), an email, the repository's name or owner, the
  folder's name, the user or host name, or a word of
  `docs/general/private-terms.txt`.
- **The reason is given.** The agent sees why and rewrites the query; it does
  not work around the hook. The file and the hooks are in `CODEOWNERS`.

| Tool | What is checked | How |
|---|---|---|
| Claude Code | `WebSearch`, `WebFetch` (the URL), the `web` MCP server's tools | `PreToolUse` hook in `.claude/settings.json`, also in CI |
| Codex | the `web` MCP server's tools | `PreToolUse` hook in `.codex/hooks.json`. Codex's own web search runs on OpenAI's side and no hook sees it, so `.codex/config.toml` turns it off (`web_search = "disabled"`); declare a search MCP server named `web` to search with the check |
| OpenCode 1.x and 2.x | `websearch`, `webfetch`, the `web` MCP server's tools (`web_*`; in 2.x also the calls made from `execute`) | the plugin `.opencode/plugins/anonymize-queries.js`, which runs the same script. It cannot see the session, so the first-query check does not apply. With a plugin in the project, OpenCode 1.x downloads its plugin library into `.opencode/` at the first start (ignored by git). A new major version of OpenCode may not load the plugin, and then nothing is checked: after one, try a search with a path and see it refused |

What no hook judges: whether rewritten code still reveals the project's
logic. That stays with the skill, and with the report, which lists the
searches made. To limit where the agents can go at all, keep the allowed
domains short (see "Public sites" above) and leave web search out of the
tools of the roles that do not need it.

## Who can change them

`.mcp.json`, `.codex/`, `opencode.json`, `.claude/` and the workflows are in
`CODEOWNERS`: a merge request that adds a server or a domain needs your
review. An MCP server runs with the token in its environment, so adding one
is a decision like adding a dependency.

<!-- nav -->
[← 7. Scenario: custom orchestrator](07-scenario-custom.md) · [Manual index](README.md) · [9. Change and upgrade →](09-change-and-upgrade.md)
<!-- /nav -->
