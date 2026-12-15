---
name: cockpit
description: Build or refresh the milestone COCKPIT, one served HTML page (docs/cockpit/index.html, made from the skill's cockpit-template.html) that shows a milestone's lanes, steps, dependencies, owners and progress, and what needs the decision-maker's OK. Use when starting a cockpit for a milestone, when someone says "update the cockpit", or after a change the decision-maker cares about (a step done, a stop, a go, a new decision needed, an ETA that moved).
---

# Cockpit

One static page per milestone. A **lead** keeps it for one **decision-maker** (founder, executive,
product owner). It must answer three questions in under ten seconds:

1. **Where are we?** (the swimlane map, the gauges)
2. **What is moving right now?** (pulsing blue steps, the "Moving now" list)
3. **What needs my OK?** (the amber band, amber steps, "needs your OK" chips)

The lead owns the page's truth. Teams build; the lead gathers, verifies and publishes. The page
never claims more than its sources show.

## What you need

- A GitHub repository whose **Issues** hold the work, with a **milestone** for it. Dependencies
  as native "blocked by" links and sub-issues help a lot; without them see "Unlinked issues".
- The **gh CLI 2.94.0 or newer** (`gh --version`), signed in with read access to the repo
  (`gh auth login`, then `gh auth status`). Older gh releases lack the `parent`, `subIssues`,
  `blockedBy` and `blocking` JSON fields; tested on gh 2.106. On GitHub Enterprise Server,
  sub-issues need GHES 3.17+ and blocked-by links GHES 3.19+.
- **python3** (the data check and the local server).
- **Claude Code**, with this folder at `.claude/skills/cockpit/` (`SKILL.md`, `check.py` and
  `cockpit-template.html`). Restart Claude Code after adding the skill so it is picked up.
- For the render check, one of:
  - the Playwright MCP server: `claude mcp add playwright -- npx @playwright/mcp@latest`
    (restart Claude Code after adding it), or
  - the Playwright library, so Claude can write a short script:
    `npm i -D playwright && npx playwright install chromium`.

Board not on GitHub (Jira, Linear ...)? Replace the board-reading step with your tracker's export
(issues, state, parent/child, blocked-by, labels). Everything else is unchanged.

### Preparing the board (once)

- **Labels.** Create the two labels the cockpit reads (rename them if you like, then use your
  names everywhere):
  ```
  gh label create needs-decision --description "Waits on the decision-maker's OK" --color FBCA04
  gh label create blocked-external --description "Stopped by something outside the team" --color B60205
  ```
- **Relationships.** On an issue page, the right-hand sidebar's **Relationships** section marks
  the issue as **blocked by** another one (and sets its parent); the **Add sub-issue** button
  under the issue description adds sub-issues. Wording may vary slightly between GitHub
  versions. Or from the command line:
  ```
  gh issue edit 123 --add-blocked-by 200
  gh issue edit 100 --add-sub-issue 123,124
  ```

## Words used here

| Word | Meaning |
|---|---|
| **lead** | the person (or team) who keeps the page; usually the milestone's lead |
| **decision-maker** | the one reader the page is for; "needs your OK" means it waits on their yes |
| **the board** | the issue tracker holding the milestone's issues |
| **native fields** | the tracker's own relationship fields (blocked-by, sub-issue/parent, milestone, labels), not words in an issue body |
| **a read** | a value someone actually looked up, with when and where ("CI run 7, read 14:02 UTC") |
| **receipt** | a link to the proof that something is done: a merged PR, a CI run, a test report, or a team's written "done, and how we verified it" |
| **adversarial verifier** | a second agent told to break a proposed change against the same sources, not to agree with it |
| **render check** | opening the page in a real (headless) browser and checking it draws correctly |
| **structural change** | anything beyond data values: a new lane, a new section, a template edit |

## Files

```
.claude/skills/cockpit/
  SKILL.md                this file
  check.py                the data check (master copy)
  cockpit-template.html   the page with fictional sample data; set-up copies it
docs/cockpit/
  index.html        the served page: cockpit-template.html with this milestone's data
  log.md            the append-only log (one timestamped line per event)
  check.py          a copy of the skill's check.py, so anyone can run it; keep the two identical
  backups/          index-vNN.html, copied before any structural change
```

`index.html` is self-contained. All data lives in ONE block:
`<script type="application/json" id="cockpit-data">`. Plain JS in the same file renders
every section. **That data block is the only thing you edit.** Never hand-edit rendered HTML,
CSS or JS for a data change.

**Commit `docs/cockpit/` after every set-up and every refresh.** `check.py` enforces "never drop
a done step" by comparing with the version committed at HEAD; an uncommitted refresh weakens the
next check. The template copy needs no commit before set-up: when the committed page is still
the template, or another milestone (a different `milestone.title`), the check skips that
comparison with a WARN and the history starts with the set-up's commit.

**One page per milestone.** A new milestone replaces the page in `docs/cockpit/`. To keep the old
one, move it to `docs/cockpit/archive/<old-milestone>/` first (`check.py` takes a page's path as
its argument, so an archived page can still be checked).

## The data model

| Key | Shape | Notes |
|---|---|---|
| `milestone` | `{title, subtitle, asOf, preparedBy}` + optional `kicker, sources, refreshedAt, showSources, footer` | `asOf` and `refreshedAt` come from the real clock (`date -u`), never typed ahead. `subtitle` = one line on what the milestone delivers (from the milestone description); `kicker` = a short line above the title; `sources` = where facts come from |
| `gauges` | `[{label, value, max, note}]` + optional `tone`, `auto` | 4-6 gauges. `tone`: `done`, `move`, `you`, `block` or empty. Prefer `auto` (`steps-done`, `nodes-done`, `needs-ok`, `moving`, `stopped`): computed from the data, so it cannot drift. A gauge with a `value` needs a real read named in its `note` |
| `owners` | `[{id, name, role}]` | teams, e.g. `{id:"pay", name:"Payments team", role:"Checkout and billing"}`. Every owner reference elsewhere is one of these ids |
| `lanes` | `[{code, name, owner, sub, eta:[4 strings]}]` | one per stream of work; `owner` is an owner id; a line containing a tick mark renders green |
| `nodes` | `[{code, lane, col, state, label, small, title, owner, note, steps}]` + optional `issue`, `descoped` | one per step on the map. `issue` = the number of the board issue the node stands for (its top-level issue; for an issue with no sub-issues, the same number as its one step); fill it for every node, because the refresh maps board rows to codes through it (`check.py` warns when it is missing or shared). `owner` is an owner id and defaults to the lane's owner. `descoped: true` = dropped work (see "Normal events") |
| `steps` | `[{label, sub, state, source}]` inside a node | the breakdown; the ring is done/total. `state`: `done`, `now` or `todo` |
| `edges` | `[{from, to, kind, why}]` | `kind`: `dep` = must finish first; `queue` = order for a shared slot |
| `asks` | `[{code, title, detail}]` | decisions waiting on the reader; `code` optional (links a node). A node in state `you` with no ask gets a card automatically |
| `moving` | `[{state, title, owners, text, next}]` + optional `code` | 8-12 rows, most important first. `state`: `done`, `now`, `you` or `block`. `owners` is an ARRAY of owner ids |
| `eta` | `[{code, item, eta, gate, confidence}]` + optional `speedup, needsOk` | one row per item worth a date. `confidence`: `done`, `medium` or `low`. `needsOk: true` shows the amber chip (also derived from a gate naming "your OK" or "your yes") |

**Codes.** A node code is lane code + step number: `A1, A2, P3`. People talk in codes, so never
renumber. A new step takes the next free number in its lane and the next free column.

**Columns are dependency order, not dates.** `col` is a global slot shared by every lane. A
node sits in a later column than everything it waits on (the page warns when an edge points
left). Leave columns empty rather than pack them.

**States.**

| node `state` | meaning | look |
|---|---|---|
| `ok` | done, with a receipt | green dot, tick |
| `now` | moving right now | blue, pulsing ring |
| `you` | waits on the decision-maker's OK | amber card behind the dot |
| `block` | stopped | red dashed card, `!` |
| `""` | next / not started | grey |

Step `state` is `done`, `now` or `todo`. A `you` node's `now` step renders amber.

**Edges.** Draw an arrow only when a source proves it (a native "blocked by" link on the board,
or a logged "after X"). `why` is a short plain sentence; it becomes the arrow's hover title. The
detail panel derives "Waits on" and "Unblocks" from edges, so never write those lists by hand.

**Asks.** Name the exact thing the reader says yes to: "Approve the store listing copy", never
"decision needed".

## Reading the board (conventions)

One read gets everything for a milestone:

```
gh issue list --repo <OWNER/REPO> --milestone "<NAME>" --state all --limit 500 \
  --json number,title,state,stateReason,labels,assignees,url,updatedAt,parent,subIssues,blockedBy,blocking,closedByPullRequestsReferences
```

The milestone's own title and description (open AND closed milestones, every page):

```
gh api --paginate "repos/<OWNER/REPO>/milestones?state=all&per_page=100" \
  --jq '.[] | select(.title=="<NAME>") | {title, description, state, due_on}'
```

Or one issue through GraphQL:

```
gh api graphql -F owner=<OWNER> -F repo=<REPO> -F n=<NUMBER> -f query='
query($owner:String!,$repo:String!,$n:Int!){ repository(owner:$owner,name:$repo){ issue(number:$n){
  number title state stateReason parent{ number }
  subIssues(first:50){ nodes{ number title state stateReason } }
  blockedBy(first:50){ nodes{ number } }
  blocking(first:50){ nodes{ number } }
  closedByPullRequestsReferences(first:10, includeClosedPrs:true){ nodes{ number state } } } } }'
```

### Nodes and steps

- **Which issues are nodes.** An issue whose parent is also in this milestone is a **step of its
  parent's node, never a node of its own**, even though `gh issue list` returns it as its own
  row. Only issues with no parent in the milestone become nodes. Deeper levels (a sub-issue's own
  sub-issues) are not drawn: they belong to their step, which maps to the top-most ancestor that
  is a node.
- **Steps.** A node's steps are its direct sub-issues. An issue with no sub-issues gets ONE step:
  the issue itself (`source: "issue #N"`). The node records its own issue number in `issue`.
- **Board row to code.** A row is a node's issue (`nodes[].issue`) or a step's issue (a step
  `source` of `issue #N`). A row that maps to neither is new work: a new node only if it has no
  parent in the milestone, else a new step of its parent's node.
- **Step state.** Closed with `stateReason` `COMPLETED` = `done`. Open with a linked open pull
  request (`closedByPullRequestsReferences`) = `now`; an open sub-issue labelled
  `needs-decision` is also `now` (it renders amber in a `you` node). Anything else open = `todo`.
  A sub-issue closed as `NOT_PLANNED` or `DUPLICATE` is **dropped**: leave it out of the step list
  (so the ring can complete) and record it in the node's `note` ("dropped: #N, not planned").
- **Node state, in this order of precedence** (the first rule that matches wins; labels count
  only on OPEN issues, so a closed issue's leftover label is ignored):
  1. the node's issue is closed as `NOT_PLANNED` or `DUPLICATE`, or moved out of the milestone:
     descoped (see "Normal events");
  2. the node's issue is closed as `COMPLETED`: `ok`;
  3. labelled `blocked-external`, or waits on an open issue outside the milestone: `block`;
  4. it or any open step is labelled `needs-decision`: `you`;
  5. any step is `now`: `now`;
  6. every step is `done`: `ok`;
  7. otherwise `""`.
- **Moving now** = an open issue with a linked open pull request. An assignee alone does not show
  work is moving.
- **Needs the decision-maker** = an open issue labelled `needs-decision`. It becomes an ask titled
  with the exact yes.

### Edges

- **Map each end of a blocked-by link to its node**: a sub-issue maps to its parent's node (the
  top-most ancestor that is a node). Then:
  - both ends in the same node: no edge (it is order inside one node);
  - several links between the same two nodes: ONE edge, with a `why` covering them;
  - the blocker is **outside the milestone**: no edge. Write `waits on outside: <repo>#N` in the
    step's `sub` (or the node's `note` when the node's own issue is the blocked one). While that
    blocker is open, the node is `block`.
- **Cycles.** Columns are found by walking the graph: a node's column = 1 + the largest column of
  what it waits on (0 when it waits on nothing). If the walk meets a node already on its own
  path, that is a cycle: **stop, do not loop, and list the cycle for the lead** (codes and issue
  numbers). Place nothing in the cycle until the lead says which link is wrong. `check.py` also
  refuses a cycle.
- **Unlinked issues**: when a node has no native blocked-by links, list it as unlinked and ask the
  lead for the order of work. Record each answer as a log line ("A3 after A2") and cite that line
  as the edge's source. Never draw an arrow nobody can point to.

### Owners

Owners come from the repo's team labels (for example `team:*`) or an assignee-to-team mapping the
lead names. If the repo has neither, propose owners from the assignees, **ask the lead once**,
record the answer in `owners[]` and as one log line, and reuse it on every refresh.

## Normal events

- **Descoped work** (the node's issue closed as `NOT_PLANNED` or `DUPLICATE`, or moved out of the
  milestone): keep the node (codes are never dropped), set `state: ""` and `descoped: true`,
  write `descoped <date>` in `small` and in `note` with the source. It renders faded and is left
  out of every count.
- **Reopened issue**: keep the done step (never drop a done step) and add a new step
  "Fix after reopen" in state `now`, sourced to the reopen. The node goes back to `now`.
- **Fewer than 4 dated items in a lane**: pad the lane's eta lines with `(no more items)` or
  `not estimable yet`. Never invent a date to fill a line.

## Writing rules

1. **Plain words** a non-engineer reads at a glance: "Staging check", "first live charge",
   "needs your OK". No internal ids, hashes or jargon in labels. A short receipt (a run number,
   8 hex characters) may appear only in `small` or a note. *Why: the reader is not an engineer
   and reads between other work.*
2. **Every number from a read.** A count, time, percentage or receipt on the page is one
   somebody actually read, and it says what it is. Nobody read it, it does not appear.
   *Why: one wrong number and the reader stops trusting every number.*
3. **Estimates are labelled and never schedule anything.** Lane ETA lines say `est.`, `(low)`,
   `done`, `needs your OK`, `not estimable yet` or `(no more items)`; table ETAs read `est. 03-10..12`, `not estimable yet`
   or `DONE <date time>`. An ETA is never earlier than the ETA of what it waits on.
   *Why: an unlabelled date gets read as a promise.*
4. **Plans are dependency-ordered.** A step starts the moment its predecessors finish.
   *Why: calendar slots hide idle days.*
5. **Stamp from the real clock.** `asOf` and `refreshedAt` come from `date -u`.
   *Why: AI agents invent plausible times, and a stale page that looks fresh misleads.*
6. **Every step carries a `source`** (issue, PR, run, log line with time, team note).
   *Why: anyone can check any claim in one click.*
7. **Never invent a step.** Add a node only for genuinely new work no node can hold.
   *Why: invented steps make progress look slower or faster than it is.*
8. **Never drop a done step.** When a step list is rewritten, every old done step stays. A done
   step may be relabelled (rule 13) only if it keeps its `source`: `check.py` matches done steps
   by label, then by source.
   *Why: finished work silently vanishing is the commonest way a summary lies.*
9. **Forbidden content**, checked mechanically before publishing: secrets, keys, tokens,
   account ids, any 12+ digit number, IP addresses, emails, internal hostnames, customer or
   partner data. Any hit blocks the publish. *Why: the page gets forwarded.*
10. **Lengths.** Node label: two lines of at most ~14 characters. `small`: up to three lines
    of at most ~16. Lane `sub` at most ~33; lane `eta` exactly 4 lines of at most ~31.
    Moving-now titles at most 70. Too long: shorten the words, never shrink the font.
    *Why: the map has fixed slots; overflow overlaps neighbours.*
11. **"Needs your OK" is unmissable**: amber is reserved for it and nothing else (a selected
    step's "waits on" arrows are orange, its "unblocks" arrows blue). *Why: if amber means two
    things the reader stops trusting it.*
12. **Name the point of no return.** For a run (a migration, a release), the note says which
    steps change nothing and which step first changes something that cannot be undone.
    *Why: the reader needs to know when an OK stops being reversible.*
13. **Fix stale labels** in the same refresh that shows them stale. *Why: one stale label makes
    the whole page look stale.*
14. **Few accurate changes beat many.** *Why: every change is a claim someone must be able to
    check.*

## Design rules (do not break when editing the template)

- **Colour only from the tokens on `:root`** (`--done --move --you --block --idle --accent`),
  redefined for dark under `prefers-color-scheme` (guarded so `data-theme="light"` wins) and
  under `data-theme="dark"`. *Why: one place to restyle, and dark mode cannot drift from light.*
- **IBM Plex Sans + Plex Mono only**; Mono with tabular numbers for every code, number and stamp.
  No other external loads (the font links can be removed; the fallback stack takes over).
  *Why: tabular digits keep columns of numbers aligned, and no other load means the page works
  offline and leaks nothing.*
- **Section order:** header, gauges, needs-your-OK band, detail panel, map, moving now, owners,
  ETA table, footer. *Why: it follows the three questions; what needs the reader comes before
  the detail.*
- **Below 900 px the SVG map gives way to a vertical stepper.** The page never scrolls sideways;
  the wide map scrolls only inside its own box, with a hint. *Why: a phone cannot show the map
  readably, and a page that scrolls sideways hides content.*
- **Arrows travel only in lane gutters and column channels, never over a label.** *Why: an arrow
  across a label makes it unreadable.*
- **Every clickable element is a real control** (`role="button"`, `tabindex="0"`, Enter/Space,
  visible focus). *Why: keyboard and screen-reader users read the page too.*
- **ONE delegated `document` handler** (`closest('[data-code]')`), bound on `DOMContentLoaded`.
  *Why: sections are re-rendered, so listeners bound to single elements get lost.*
- **State is never carried by colour alone** (tick, `!`, `d/n`, words). *Why: colour-blind
  readers and grey-scale printouts.*
- **`prefers-reduced-motion` turns the pulse off.** *Why: motion can make some readers unwell.*

Map geometry, if you need to change it: `LEFT=210` (lane label column), `CW=106` (column
width), `LH=156` (lane height), `TOP=30`, `DOTY=32` (dot centre below lane top), `GUT=30`
(gutter at the bottom of each lane). Node x = `LEFT + CW/2 + col*CW`.

## Where facts come from (the only allowed sources)

1. **The issue board**: one issue per real piece of work, with the board's NATIVE fields
   (blocked-by, sub-issue/parent, labels, milestone). The dependency graph is read off the
   board, never reconstructed from chat. If the board and the map disagree, fix one of them in
   the same refresh.
2. **The log** (`docs/cockpit/log.md`): append-only, one line per event,
   `YYYY-MM-DD HH:MM UTC | code | what happened | pointer`. The lead or any team member appends
   a line the moment a step finishes, stops, needs a decision, or an order of work is agreed
   (prompt (f) does it). A refresh reads the lines since `milestone.refreshedAt`.
3. **Each team's note or receipt**: what it did, what it verified, what is next. A team's claim
   enters the page only with its receipt.

Nothing else: not memory, not a guess, not "it is probably done by now".

## Starting a cockpit

1. `docs/cockpit/index.html` is a copy of `.claude/skills/cockpit/cockpit-template.html` (copy it
   if it is missing; if the template is missing too, stop and ask the lead for the kit's file,
   never rebuild it from memory; if the page holds another milestone, ask before replacing it).
   Create `log.md`, copy `.claude/skills/cockpit/check.py` to `docs/cockpit/check.py`, and create
   `backups/`.
2. Read the milestone off the board (see "Reading the board").
3. Group the nodes into 5-8 lanes by owner or stream (see "Owners").
4. Assign columns by walking the blocked-by graph (see "Edges"; stop on a cycle).
5. Fill `steps` and each node's `issue`. A step that comes from a sub-issue has `source` exactly
   "issue #N" (the refresh maps board rows to codes through that); put a proving PR or log line in
   the step's `sub` or the node's `note`. Other steps cite the issue, PR or log line that proves them.
6. Build `asks` from `needs-decision` issues, `moving` from issues active in the last 7 days,
   `gauges` from `auto` values only (delete every sample gauge with no real read behind it),
   and `milestone` from the milestone's own title and description.
7. Replace the sample data, stamp from the clock, run `check.py` (it refuses the template's
   sample markers), render-check, serve.
8. Commit `docs/cockpit/`.
9. Share it with the decision-maker (below).

## Sharing the page

The page is one file and it is your internal plan. Pick what fits your access rules:

- Commit it and let the decision-maker open `docs/cockpit/index.html` from the repository
  (download the raw file, or a checkout).
- An internal static host behind your company sign-in.
- GitHub Pages **with access control, which exists only on GitHub Enterprise Cloud**. On GitHub
  Free, Pro and Team, a Pages site is public on the internet even when the repository is private,
  so do not use Pages for a private plan there.

**Watch out:** if your repository already publishes GitHub Pages from `/docs`, then
`docs/cockpit/` is published with it. Check the repository's Pages settings, or keep the cockpit
in another folder.

Never host it publicly unless the plan itself is public. Refresh before each meeting with the
decision-maker, and whenever a step they care about changes.

## Refreshing (propose, verify, apply, check)

1. **Inputs**: the log lines since `refreshedAt`, the board changes since then, the node issues
   that left the milestone since then (a read without the milestone filter, matched on
   `nodes[].issue`: the milestone read cannot see them), the current data, the current UTC time.
2. **Propose** (parallel, read-only): one agent per group of 2-4 lanes returns ONLY changes
   for its lanes, each with a `why` citing the source line:
   `{nodes:[{code, state?, label?, small?, note?, steps?, descoped?, why}], lanes:[{code, sub?, eta?, why}], new_nodes:[...]}`.
3. **Verify** (adversarial, one verifier per proposal): try to break it. Remove unsourced
   claims, fix wrong numbers, revert state flips without a receipt (`now` to `ok` needs one),
   strip forbidden content, enforce lengths, restore any dropped done step, drop no-op items.
4. **Moving now and ETA**: rebuilt the same way (builder, then adversarial verifier).
5. **Apply** deterministically: unknown codes are skipped and logged, never created
   implicitly; only non-empty fields overwrite; new nodes take the next free column; print a
   change log for the lead.
6. **Stamp** `asOf` and `refreshedAt` from `date -u`; run `check.py`; render-check after any
   structural change; back up first if the change is structural.
7. **Commit** `docs/cockpit/` (the next check compares against this commit).
8. **Spot-check**: the lead opens two or three changed sources at random before telling the
   decision-maker the page is fresh.

Expect 5-15 minutes and about 8 subagents for a 7-lane cockpit. For one small change, the
"add a step" prompt is cheaper.

## Verification

### 1. Data check (every publish)

`check.py` sits next to this file; set-up copies it to `docs/cockpit/check.py`. Run
`python3 docs/cockpit/check.py` from any directory inside the repository (it finds the repository
root with `git rev-parse`; outside git it checks the `index.html` next to itself; or pass a path).
It exits non-zero on an ERROR. It checks:

- forbidden content (long numbers, IP addresses, emails; extend its `FORBIDDEN` list with your
  own key prefixes, internal domains and customer names);
- the template's sample markers, each compared exactly (`milestone.kicker` is
  "Sample milestone · fictional data", `milestone.preparedBy` is "Release lead (sample)", an
  `owners[].id` is "sample-launch-team", a `gauges[].label` is "Staging env (sample)" or
  "Main branch (sample)"): one left over means set-up is unfinished;
- node issue numbers: a WARN when one is missing or two nodes share one;
- states, owner ids, lanes, columns, lengths, estimate wording, edges that point left, and
  dependency cycles;
- against the version committed at HEAD: no code removed, no done step dropped (a done step is
  matched by label, then by source). Skipped with a WARN before the first commit, when the
  committed page is still the template, or when it is another milestone.

Known false positive: a bare four-part version number (four numbers joined by dots) looks like an
IP address; write it with a leading `v`, as in `v1.2.3.4`.

Fix every ERROR by correcting the data, never by editing `check.py`. A WARN may stay only when
clearing it would need invented data; list each one in your report.

### 2. Render check (after any structural change)

Use a headless browser (Playwright, see "What you need"), from a subagent so the main context
stays clean. Serve `docs/cockpit/` locally (`python3 -m http.server 8080 --directory docs/cockpit`).

- Load at 1440 px and at 390 px wide.
- Click two dots on the map (and tap two rows in the phone stepper): the detail panel (`#dtl`)
  shows THAT step's ring, step list, note and working "Waits on" / "Unblocks" buttons; the URL
  carries `#CODE`. Selectors differ by width: wide-map dots are SVG `g.hit[data-code]` inside
  `.mapwide`; below 900 px that map is hidden and stepper rows are `div.nd[data-code]` inside
  `.mapnarrow`. A tap smooth-scrolls up to `#dtl`; wait for it before reading the panel. On first
  load the page selects a moving step (or the first) and sets its `#CODE`.
- Zero console errors, and no `[cockpit]` data warnings.
- No horizontal page scroll at either width
  (`document.documentElement.scrollWidth <= innerWidth`).
- Light and dark both readable (the header's Theme button cycles auto / dark / light).
- Enter and Space activate a focused dot; the focus ring is visible.

Report pass or fail per check; fix and re-check before telling the decision-maker.

## What the lead never does

- Types a stamp, a number or a done state without a read.
- Lets an estimate decide when work starts.
- Drops a finished step, or invents one.
- Hand-edits rendered output instead of the data block.
- Publishes with a forbidden-pattern hit, a console error or a horizontal scroll.
- Lets a team's claim in without its receipt.
- Leaves a refresh uncommitted.
