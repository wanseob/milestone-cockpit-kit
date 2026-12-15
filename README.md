# milestone-cockpit-kit

One served HTML page a milestone lead keeps for the decision-maker, plus a drop-in
[Claude Code](https://code.claude.com/docs/en/overview) skill and copy-paste prompts
that build it from your GitHub issues and keep it true.

**Live guide and demo:** <https://wanseob.github.io/milestone-cockpit-kit/> (the same page as
`docs/index.html`, served by GitHub Pages).

![The cockpit template on its fictional sample milestone: gauges, the amber "Needs your OK" band, the detail panel and the swimlane map](docs/screenshot.png)

The page answers three questions, in this order, in under ten seconds:

1. **Where are we?** A swimlane map: one row per stream of work, one dot per step, a progress
   ring on each dot, arrows for "must finish first". Gauges on top give the totals.
2. **What is moving now?** Pulsing blue steps and a short "Moving now" list: who owns each item
   and what comes next.
3. **What needs my OK?** One amber band with every decision waiting on the reader, each named as
   the exact thing to say yes to. Nothing else on the page is amber.

## Quick tour

- **Header and gauges**: the milestone, when the page was last refreshed (from the real clock),
  and 4-6 totals computed from the data (steps done, needs your OK, moving, stopped).
- **Needs your OK**: the amber band. Each card says what you are approving.
- **Detail panel**: click any dot (or tap a row on a phone) to see that step's ring, its list of
  sub-steps with a source for each, its owner, and what it waits on and unblocks.
- **The map**: columns are the order of work, never dates. A selected step's arrows light up:
  orange for what it waits on, blue for what it unblocks. Below 900 px the map becomes a
  vertical stepper.
- **Moving now, owners, ETA table**: the 8-12 things in motion, who is in charge of what, and
  labelled estimates ("est. 03-10..12", "not estimable yet") that never schedule anything.

To see it running on fictional data, open the guide page (above) or open
`skills/cockpit/cockpit-template.html` in a browser.

## Set it up in 15 minutes

About 15 minutes if your board already uses "blocked by" links; about an hour the first time if
it does not (prompt (a) asks you for the order of work).

1. **Install the skill.** Copy `skills/cockpit/` (`SKILL.md`, `check.py` and
   `cockpit-template.html`) into your repository at `.claude/skills/cockpit/`, then restart
   Claude Code.
2. **Add the page.** Copy `cockpit-template.html` to `docs/cockpit/index.html` in your
   repository. No need to commit it yet: prompt (a) commits at the end (and makes the copy
   itself if you skip this step).

   From your repository's root, steps 1 and 2 are:
   ```
   git clone --depth 1 https://github.com/wanseob/milestone-cockpit-kit ../milestone-cockpit-kit
   mkdir -p .claude/skills docs/cockpit
   cp -R ../milestone-cockpit-kit/skills/cockpit .claude/skills/
   cp .claude/skills/cockpit/cockpit-template.html docs/cockpit/index.html
   ```
3. **Prepare the board** (once). Create the two labels the cockpit reads:
   ```
   gh label create needs-decision --description "Waits on the decision-maker's OK"
   gh label create blocked-external --description "Stopped by something outside the team"
   ```
   Link dependencies natively: on an issue page, the sidebar's **Relationships** section marks
   it **blocked by** another issue, and the **Add sub-issue** button under the description adds
   sub-issues. Or: `gh issue edit 123 --add-blocked-by 200` and
   `gh issue edit 100 --add-sub-issue 123`.
4. **Run prompt (a)** from [PROMPTS.md](PROMPTS.md) in Claude Code, with your milestone name,
   repository, the decision-maker's time zone, your labels and where teams come from. It
   proposes lanes for you to confirm, fills in the page's data, runs the check, serves the page
   locally and ends with a commit of `docs/cockpit/`.
5. **Run prompt (c)** for a render check (wide and phone widths, console errors, clicks).

From then on: prompt (f) logs an event the moment it happens, prompt (b) refreshes the page
before each meeting (and ends with a commit), prompt (e) gives a ten-second status.

## The model in brief

- **Lanes** are streams of work (API, Payments, QA ...), each with an owner team.
- **Nodes** are the dots: one per top-level issue in the milestone, coded lane letter + number
  (`A1`, `P3`), each recording its issue number. Codes are never renumbered.
- **Steps** are a node's sub-issues (an issue with none has one step: itself). A sub-issue is
  always a step inside its parent's dot, never a dot of its own. The ring is steps done / total.
- **Edges** come only from native "blocked by" links (or a logged "X after Y" the lead agreed).
  Links to a sub-issue attach to its parent's dot; a blocker outside the milestone is a
  "waits on outside" note, not an arrow; a loop is reported, not drawn.
- **States**: done (green, tick), moving now (blue, pulsing), needs your OK (amber), stopped
  (red, `!`), next (grey). Closed beats any label; a sub-issue closed as not planned is dropped
  from the ring.
- **All data** lives in one data section at the end of `index.html`; plain JavaScript draws
  everything else. No framework, no build step.

The full model, board-reading rules and refresh procedure are in
[skills/cockpit/SKILL.md](skills/cockpit/SKILL.md).

## The rules that make it trustworthy

- **Only three sources**: the issue board, an append-only log (`docs/cockpit/log.md`), and each
  team's receipt. Not memory, not "probably done by now".
- **Every number from a read**, and every step carries a source anyone can open.
- **Estimates are labelled** and never schedule anything; columns are dependency order.
- **Stamp from the real clock** (`date -u`), never a typed time.
- **Never invent a step, never drop a done one.** `check.py` compares the page with the last
  commit and refuses a dropped done step or a removed code, which is why every set-up and
  refresh ends with a commit. (When the last commit is still the template or another
  milestone, it skips that comparison with a WARN: a new cockpit starts a fresh history.)
- **Amber means "needs your OK" and nothing else.**
- **Nothing private**: the check blocks long numbers (account ids), IP addresses and emails, and
  you extend it with your own customer names and internal domains.
- **Adversarial verification**: each refresh is proposed by one set of agents and attacked by
  another before anything is applied.

## Files

```
README.md                         this file
LICENSE                           MIT
PROMPTS.md                        six copy-paste prompts: set up, refresh, render check,
                                  add a lane or step, ten-second status, log an event
skills/cockpit/                   copy this whole folder to .claude/skills/cockpit/
  SKILL.md                        the Claude Code skill
  check.py                        the data check (set-up also copies it to docs/cockpit/check.py)
  cockpit-template.html           the page, with fictional sample data (becomes
                                  docs/cockpit/index.html)
docs/index.html                   the guide page: the model, a live demo, downloads, the prompts
docs/guide.src.html               the guide page's source shell
docs/screenshot.png               the picture above (fictional sample data)
scripts/build-guide.py            rebuilds docs/index.html from the files above
```

After editing the template, the skill, `check.py` or the prompts, rebuild the guide page:
`python3 -I scripts/build-guide.py`. It embeds exact copies of those four files.

## Requirements

- **gh CLI 2.94.0 or newer** (`gh --version`), signed in with read access (`gh auth status`).
  Older releases lack the `parent`, `subIssues`, `blockedBy` and `blocking` fields the prompts
  read; tested on gh 2.106. On GitHub Enterprise Server, sub-issues need GHES 3.17+ and
  blocked-by links GHES 3.19+.
- **Python 3** for `check.py` and the local server (standard library only).
- **Claude Code** for the skill and prompts (optional: the page and the check work without it).
- **Optional, for the render check: Playwright**, either as the MCP server
  (`claude mcp add playwright -- npx @playwright/mcp@latest`) or as the library
  (`npm i -D playwright && npx playwright install chromium`).

Board not on GitHub? Replace the board-reading step of prompt (a) with your tracker's export
(issues, state, parent/child, blocked-by, labels); the rest is unchanged.

## Viewing the guide page

- **Locally**: open `docs/index.html` in a browser. It is one self-contained file.
- **On GitHub Pages**: in this repository's settings, publish Pages from the `/docs` folder of
  the default branch. Do this only on a **public** repository such as this kit.

A note for your own cockpit: GitHub Pages can be access-controlled **only on GitHub Enterprise
Cloud**. On Free, Pro and Team plans a Pages site is public on the internet even when the
repository is private. If your repository publishes Pages from `/docs`, `docs/cockpit/` is
published with it. Keep a private plan in the repository or on an internal host behind your
sign-in.

The page loads the IBM Plex fonts from Google Fonts when it opens. For an offline or private
cockpit, delete the three font links in its `<head>`; the fallback font stack takes over.

One page per milestone: a new milestone replaces `docs/cockpit/index.html` (move the old page to
`docs/cockpit/archive/<old-milestone>/` first to keep it).

## License

MIT. See [LICENSE](LICENSE).

Originally built at guuey.
