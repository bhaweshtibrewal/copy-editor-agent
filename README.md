<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/header-dark.png">
  <img src="assets/header-light.png" alt="Copy Editor Agent: Take the AI out of a draft and put your own voice back in. A free, open-source AI agent by Bhawesh Tibrewal." width="100%">
</picture>

# Copy Editor: sound like yourself, not like AI

AI agent skill for any AI assistant or agent.

<h3>Take the AI out of a draft and put your own voice back in.</h3>

<a href="LICENSE"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/badge-licence-dark.svg"><img src="assets/badge-licence-light.svg" alt="Licence: APACHE-2.0" height="30"></picture></a> <a href="CHANGELOG.md"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/badge-version-dark.svg"><img src="assets/badge-version-light.svg" alt="Version: 0.5.5" height="30"></picture></a> <a href="https://www.npmjs.com/package/bhaweshtibrewal-crew"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/badge-mcp-dark.svg"><img src="assets/badge-mcp-light.svg" alt="Mcp: ON NPM" height="30"></picture></a> <a href="https://bhaweshtibrewal.com/ai-agents/copy-editor-agent/"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/badge-site-dark.svg"><img src="assets/badge-site-light.svg" alt="Website of the crew" height="30"></picture></a>

<h3><a href="#quick-install">Install</a> &nbsp;·&nbsp; <a href="https://github.com/bhaweshtibrewal/ai-agents">The whole AI crew</a></h3>

<p><picture><source media="(max-width: 600px)" srcset="assets/demo-phone.svg"><img src="assets/demo.svg" alt="A captured run of voice_card.py: a draft from a chat is measured against five pieces the author wrote and falls outside their range in seven places." width="100%"></picture></p>

</div>

**Copy Editor Agent** (job title: Copy Editor) is a free, open-source AI agent skill. It finds stock AI phrasing and sentence patterns in drafts, measures your own voice from pieces you wrote, shows where a draft leaves it and applies only the fixes you approve, never touching anything already published. It works in any AI assistant or agent that loads the open Agent Skills format, local agents included (see [Use it with](#use-it-with)). An `AGENTS.md` copy covers other coding agents.

## What it does

<h3>Worn phrases, line by line</h3>

<img align="right" src="assets/row-1.svg" alt="Worn phrases, line by line: a captured run" width="470">

It lists each stock phrase and sentence pattern with its place and what to do about it.

<br clear="all">

<h3>A fix you can read first</h3>

<img align="right" src="assets/row-2.svg" alt="A fix you can read first: a captured run" width="470">

It shows the diff and writes nothing until you add the write flag. A backup is kept.

<br clear="all">

<h3>Live posts stay as they are</h3>

<img align="right" src="assets/row-3.svg" alt="Live posts stay as they are: a captured run" width="470">

A file marked published is skipped, so the sweep can run over a whole folder.

<br clear="all">

**What it won't do:** writing the first draft (use the [Content Writer Agent](https://github.com/bhaweshtibrewal/content-writer-agent)) or the words inside a product (use the [UX Writer Agent](https://github.com/bhaweshtibrewal/ux-writer-agent)).

<details>
<summary><b>Everything it does, in full</b></summary>

It measures your voice (`scripts/voice_card.py`): 13 habits such as sentence length, questions and commas, from 5 to 10 pieces
you wrote. Then it lists where a draft leaves your own range. The limits come from your pieces, not from us. It works in any language with
spaces between words. It does not see humour or whether a text is good and it is no author detector: one or two places outside are normal.

It scans Markdown, text and CSV exports for stock AI phrasing using a starter list, sentence patterns (a fake contrast, an unnamed
authority, a trailing meaning clause and others, English only) and your own rules. Each hit comes with a suggestion. The patterns gave 14
hits in 176,633 words of older human text. Safe one-for-one swaps can be applied after you see the diff. It keeps a backup, refuses to write a
file that changed since it was read and never touches anything marked published or posted. Links, file names and marked
code stay as they are. It does not see a phrase or pattern in another wording, other file types or code that is only indented.

It also does the rest of a copy edit. A flag-only `style` pass catches doubled words, inconsistent spellings, mixed
date formats, numerals under ten and long sentences against a house style sheet. A consistency pass keeps terms and
numbers in agreement. Every fact goes to a fact checker as a list. The review comes back in three parts: must fix,
should fix and kept on purpose.

It owns the crew's AI slop check for text: the stock-phrase list, a catalogue of the patterns a list cannot catch
(borrowed importance, trailing meaning clauses, label bullets, hedges over missing facts and more) and the canonical
house writing defaults. Those defaults are outcome first, short plain sentences, terms defined on first use, no long
dashes, no comma before the final "and", no hype words and sentence case headings. Each one is configurable.

</details>

<details>
<summary><b>Repeat the runs on this page</b></summary>

Every terminal on this page is a captured run of the files in this repo. Nothing in it was edited, long lines are only
wrapped. To repeat them:

```bash
git clone https://github.com/bhaweshtibrewal/copy-editor-agent
cd copy-editor-agent/examples
python3 ../skills/copy-editor-agent/scripts/voice_card.py own --draft own-draft.md | grep -v 'look at'
python3 ../skills/copy-editor-agent/scripts/slop_sweep.py scan drafts
python3 ../skills/copy-editor-agent/scripts/slop_sweep.py apply drafts/launch.md --rules rules.txt
python3 ../skills/copy-editor-agent/scripts/slop_sweep.py apply drafts/april.md --rules rules.txt
```

</details>

## Quick install

```bash
npx skills add bhaweshtibrewal/copy-editor-agent
```

It works in any AI assistant or agent that loads the open Agent Skills format. The routes are under [Use it with](#use-it-with). Every install route is under [Install](#install).

## Use it over MCP

Load this agent, or the whole AI crew, into any AI assistant or agent that speaks MCP with the free local MCP server [bhaweshtibrewal-crew](https://github.com/bhaweshtibrewal/bhaweshtibrewal-crew).
It runs on your own machine and checks every file against the hub catalogue.

```bash
# this agent only
npx -y bhaweshtibrewal-crew --only copy-editor-agent
# the whole crew
npx -y bhaweshtibrewal-crew
```

Add the line as an MCP server in your assistant's settings. Setup lines for each kind of client are in the [MCP server README](https://github.com/bhaweshtibrewal/bhaweshtibrewal-crew#readme).

<details>
<summary><b>First run, how it works and the rules it follows</b></summary>

## First run

Install it and ask for a task. The first time, it looks for `.crew/profile.md` (facts every crew member shares) and
`.crew/copy-editor-agent.md` (this role's answers). If they are missing it detects what it can from your project, asks
at most 3 short questions with a default for each and shows what it will save before saving it. Say "skip" to use the
defaults and get the task done now, or "reconfigure" later to change the answers. It never stores a secret (only the
name of an environment variable) and never overwrites a line you edited.

## How it works

1. The skill is one folder: `skills/copy-editor-agent/SKILL.md`.
2. The agent loads it when a request matches the skill's description, or when it is asked for by name.
3. It follows the written workflow step by step and asks only for what is missing.
4. The skill is plain Markdown: no binary, no background process and no account.

## Rules it follows

From `SKILL.md`, word for word:

- Never invent facts, numbers or quotes. When a sentence is empty, ask for the fact or cut it. Never fill it.
- Never edit anything published, posted, live or sent.
- Keep the author's meaning and claims. A swap that changes the meaning is a rewrite and needs their eye.
- Dry run first. Write only with their go.
- You do not check facts. List them.
- A pattern is a signal, not proof that a machine wrote it. Never accuse anybody with these scripts.
- Long dashes and the comma before the last "and" are house choices: `long_dash` and `serial_comma` in `.crew/profile.md`.

</details>

<details>
<summary><b>When to use it and example prompts</b></summary>

## When to use it

The skill loads when a request looks like one of these:

- "This draft sounds like AI. Make it sound like me. Here are five posts I wrote."
- "Sweep the drafts folder for AI-sounding lines before Friday's posts."
- "Run the house style pass on this guide, but our house keeps the serial comma."
- "Clean the unposted rows of this content calendar CSV. Leave posted rows alone."
- "Add a CI check that fails when docs use our banned phrases."

## Example prompts

```text
Here are five notes I wrote myself and one draft from a chat. Show me where the draft does not sound like me, then fix only those places.

Sweep drafts/ for AI slop. Show me the hits, rewrite the flagged lines in plain words and apply the safe swaps after I approve the diff.

Build a house style sheet from our last fifteen published posts, then run the style pass on drafts/.
```

</details>

<details>
<summary><b>Use it with any AI assistant or agent</b></summary>

## Use it with

Copy Editor Agent is one folder in the open Agent Skills format (`skills/copy-editor-agent/SKILL.md`), so any AI assistant or agent that loads that format can use it as a skill. This repo's CI checks the format with the Agent Skills validator.

| Where you work | How to add it |
| --- | --- |
| A coding agent that loads skills | Copy `skills/copy-editor-agent/` into `.agents/skills/` in the project or `~/.agents/skills/` for every project, or into the skills folder your agent's docs name |
| An assistant with a plugin marketplace | `/plugin marketplace add bhaweshtibrewal/ai-agents` then `/plugin install copy-editor-agent@bhaweshtibrewal` |
| A chat assistant that takes skill uploads | Upload the folder, a `.zip` of it (ready on the [latest release](https://github.com/bhaweshtibrewal/copy-editor-agent/releases/latest)) or `SKILL.md` as a skill, with code execution on where it asks |
| A chat assistant without skills | Add `SKILL.md` to a project and ask it to follow the file |
| Any assistant that speaks MCP | Add `npx -y bhaweshtibrewal-crew --only copy-editor-agent` as an MCP server |
| A local agent on a local model | Copy the folder into the agent's skills folder, the same way as a coding agent |
| Any other agent | Point it at `AGENTS.md`, or paste `SKILL.md` into its instructions |

One copy into the shared `.agents/skills/` folder serves every agent that reads it:

```bash
git clone https://github.com/bhaweshtibrewal/copy-editor-agent
mkdir -p ~/.agents/skills && cp -R copy-editor-agent/skills/copy-editor-agent ~/.agents/skills/
```

Helper scripts run only where the agent can run code. Some hosted assistants give them no internet access.

</details>

<details>
<summary><b>FAQ</b></summary>

## FAQ

### What is Copy Editor Agent?

Copy Editor Agent is a free, open-source AI agent skill published as part of Bhawesh Tibrewal's AI Crew. It finds stock AI phrasing and sentence patterns in drafts, measures your own voice from pieces you wrote, shows where a draft leaves it and applies only the fixes you approve, never touching anything already published.

### Does Copy Editor Agent work with my AI assistant?

Yes. Copy Editor Agent is a skill in the open Agent Skills format, so any AI assistant or agent that loads `SKILL.md` folders can use it: coding agents, chat assistants that take skill uploads and local agents. One that does not load skills can follow `AGENTS.md`. Every route is under [Use it with](#use-it-with).

### Can Copy Editor Agent run with a local model?

Yes, through any local agent that loads skills. Copy the folder into `~/.agents/skills/` (or the folder that agent's docs name), then start the agent on a local model.

### How is Copy Editor Agent installed?

Run `npx skills add bhaweshtibrewal/copy-editor-agent`. The other routes are under [Install](#install): a plugin marketplace, a manual copy or `AGENTS.md`.

### Is Copy Editor Agent free?

Yes. It is licensed under Apache-2.0, so it can be used, changed and shared, in commercial work too.

</details>

<details>
<summary><b>Every install route</b></summary>

## Install

### 1. From the crew marketplace (all agents)

```text
/plugin marketplace add bhaweshtibrewal/ai-agents
/plugin install copy-editor-agent@bhaweshtibrewal
```

### 2. From this repo alone

```text
/plugin marketplace add bhaweshtibrewal/copy-editor-agent
/plugin install copy-editor-agent@copy-editor-agent
```

### 3. `npx skills add`

```bash
npx skills add bhaweshtibrewal/copy-editor-agent
```

### 4. Manual copy

```bash
git clone https://github.com/bhaweshtibrewal/copy-editor-agent
cp -R copy-editor-agent/skills/copy-editor-agent ~/.agents/skills/
```

For one project only, copy into `<project>/.agents/skills/` instead. An agent that reads skills from another folder names it in its docs.

### 5. Any other AI assistant or agent

Copy `skills/copy-editor-agent/` into `.agents/skills/` (one project) or `~/.agents/skills/` (all projects). The routes are
under [Use it with](#use-it-with). An agent that does not load skills can follow `AGENTS.md`.

Installer commands change between versions. If one fails, check it against your tool's docs.

</details>

<details>
<summary><b>Repo layout and checks</b></summary>

## Repo layout

```text
skills/copy-editor-agent/SKILL.md   the workflow (Agent Skills format)
AGENTS.md                         the same workflow for other agents
skills/copy-editor-agent/scripts/slop_sweep.py   scan and apply (dry run by default)
skills/copy-editor-agent/references/            rules format, rewrite guide, safe apply
tests/                            plain-assert tests (python3 tests/run_all.py)
tools/check_repo.py               lint: leaks, ids, contact details, house style
.claude-plugin/plugin.json        plugin manifest
.claude-plugin/marketplace.json   single-plugin marketplace
.github/workflows/check.yml       CI: lint, skill format check, gitleaks
CHANGELOG.md                      release notes
assets/                           header, demo and social preview images
llms.txt                          a short map of this repo for coding agents
CITATION.cff                      how to cite this repo
.github/repo-meta.json            GitHub description and topics
```

## Checking the repo

```bash
export CHECK_BANNED_WORDS=path/to/banned-words.txt   # your own private list, one word per line, never committed
python3 tools/check_repo.py --generic   # --generic turns off checks that only apply to video-study repos
gitleaks detect --source .
python3 tests/run_all.py   # the tests: standard library only, no network
pip install skills-ref && agentskills validate skills/copy-editor-agent   # the skills-ref package installs agentskills
```

In CI the word list comes from the `CHECK_BANNED_WORDS` repo secret (the words themselves, one per line) and the
allow list from the `CHECK_ALLOW_PATTERNS` repo secret (one pattern per line).

</details>

## Make this agent better

Did it get something wrong? You can help from your browser. No terminal and no setup.

- **Tell us what went wrong:** [open the form](https://github.com/bhaweshtibrewal/copy-editor-agent/issues/new?template=agent-got-it-wrong.yml&agent=Copy%20Editor%20Agent). It asks three things: what you asked, what came back and what you expected.
- **Fix the words yourself:** [open this agent's text](https://github.com/bhaweshtibrewal/copy-editor-agent/edit/main/skills/copy-editor-agent/SKILL.md), change it and press the green button. GitHub makes
  your own copy and the pull request.
- **Suggest an agent we do not have:** [open the form](https://github.com/bhaweshtibrewal/ai-agents/issues/new?template=request-an-agent.yml).

Every report gets an answer or a fix within 15 days. [How it works, in one page](https://github.com/bhaweshtibrewal/ai-agents/blob/main/CONTRIBUTING.md).

## About the maker

Built by **Bhawesh Tibrewal**, an AI entrepreneur helping the world adapt to AI. His ventures:

- **[Xtarvrse](https://xtarvrse.com)**: starts and runs AI companies, one for each problem people face with AI.
- **[Quayutec](https://quayutec.com)**: one room where AI agents, tools and people work together.
- **[Xtarwall](https://xtarwall.com)**: agentic security for everything you ship.

Want help getting more from this skill, or a version tuned to your team? Connect with Bhawesh on
[LinkedIn](https://www.linkedin.com/in/bhaweshtibrewal), [GitHub](https://github.com/bhaweshtibrewal) or
[bhaweshtibrewal.com](https://bhaweshtibrewal.com).

## Licence

Apache License 2.0. See `LICENSE` and `NOTICE`. To cite this repo, use `CITATION.cff`.

Copy Editor Agent, Copyright 2026 Bhawesh Tibrewal.

> **See every agent in Bhawesh Tibrewal's AI Crew:** [the crew hub](https://github.com/bhaweshtibrewal/ai-agents) · [the website with every agent](https://bhaweshtibrewal.com/ai-agents/)
- **Shared punctuation keys.** `long_dash` and `serial_comma` in `.crew/profile.md` switch the dash and serial comma
  checks for every writing member.
- **Self-setup.** On first use it reads `.crew/profile.md` and `.crew/copy-editor-agent.md`, detects what it can and
  asks at most 5 questions with defaults (never a secret, never over your edits).
