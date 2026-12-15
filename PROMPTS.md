# Cockpit prompts for Claude Code

Copy-paste prompts to set up and keep a milestone cockpit in your own repository. They assume:

- the skill is installed at `.claude/skills/cockpit/` (`SKILL.md`, `check.py` and
  `cockpit-template.html`, the whole of this kit's `skills/cockpit/`), and Claude Code was
  restarted after adding it;
- `docs/cockpit/index.html` is a copy of `.claude/skills/cockpit/cockpit-template.html` (prompt
  (a) makes it if it is missing; no need to commit it first);
- the **gh CLI 2.94.0 or newer** is signed in with read access to the repo (`gh --version`,
  `gh auth status`), and python3 is installed;
- for prompt (c): Playwright, either as the MCP server
  (`claude mcp add playwright -- npx @playwright/mcp@latest`) or as the library
  (`npm i -D playwright && npx playwright install chromium`).

Replace everything in `<ANGLE BRACKETS>`.

Board conventions the prompts rely on (rename the labels to yours): an open issue labelled
`needs-decision` waits on the decision-maker's OK; `blocked-external` means stopped; a closed
issue counts as done only when closed as completed. Create the labels once with
`gh label create needs-decision` and `gh label create blocked-external`. Dependencies are the
board's native links: on an issue page, the sidebar's **Relationships** section sets "blocked
by", and the **Add sub-issue** button under the description adds sub-issues (or use
`gh issue edit <N> --add-blocked-by <M>` and `gh issue edit <N> --add-sub-issue <M>`).

## (a) Set up

Run once per milestone. About 15 minutes if the board already has blocked-by links; about an
hour the first time if it does not (you will be asked for the order of work). A new milestone
replaces the page in `docs/cockpit/`: the check sees another milestone title (or the template)
in the last commit and starts a fresh history, with a WARN. To keep the old page, move it to
`docs/cockpit/archive/<old-milestone>/` first.

```text
Use the cockpit skill (.claude/skills/cockpit/SKILL.md) and set up a cockpit for the
milestone "<MILESTONE NAME>" in <OWNER/REPO>. The decision-maker is <ROLE, e.g. the product
owner>, in time zone <TIMEZONE, e.g. Europe/Berlin>; the lead preparing the page is
<LEAD TEAM>. Labels: "<needs-decision>" marks an issue waiting on the decision-maker's OK,
"<blocked-external>" marks a stopped one. Teams are given by <TEAM SOURCE: a label prefix such
as team:*, or an assignee -> team list, or "ask me">.

1. If docs/cockpit/index.html is missing, copy .claude/skills/cockpit/cockpit-template.html
   there (if that file is missing too, stop and tell me; never rebuild the template from
   memory). If docs/cockpit/index.html holds another milestone's cockpit, ask me before
   replacing it. Create in docs/cockpit/: log.md (empty append-only
   log, with a header line explaining the format "YYYY-MM-DD HH:MM UTC | code | what happened
   | pointer"), check.py (an exact copy of .claude/skills/cockpit/check.py) and an empty
   backups/ folder.
2. Read the milestone off the board with the gh CLI, nothing else. The issues, in one call:
     gh issue list --repo <OWNER/REPO> --milestone "<MILESTONE NAME>" --state all --limit 500
       --json number,title,state,stateReason,labels,assignees,url,updatedAt,parent,subIssues,blockedBy,blocking,closedByPullRequestsReferences
   The milestone's own title and description (open and closed milestones, every page):
     gh api --paginate "repos/<OWNER/REPO>/milestones?state=all&per_page=100"
       --jq '.[] | select(.title=="<MILESTONE NAME>") | {title, description, state, due_on}'
   If gh is older than 2.94.0, stop and tell me. Never infer a dependency from prose.
3. Nodes: an issue whose parent is also in this milestone is a STEP of its parent's node, never
   a node of its own, even though it comes back as its own row. Only issues with no parent in
   the milestone become nodes; deeper levels belong to their step. Each node records its own
   issue number in "issue" (for an issue with no sub-issues, the same N as its one step); the
   refresh maps board rows to codes through it. Propose 5-8 lanes and the
   owners, and show me the grouping before writing. If the repo has no team labels and I gave
   no mapping, propose owners from the assignees and ask me ONCE; record my answer in owners[]
   and as one log.md line.
4. Dependencies: map each end of every native blocked-by link to its node (a sub-issue maps to
   its parent's node). Both ends in one node: no edge. Several links between the same two
   nodes: one edge. One edge per remaining pair, kind "dep", with a short plain "why". A
   blocker outside the milestone gets no edge: write "waits on outside: <repo>#N" in the step's
   sub (or the node's note if the node's own issue is blocked). If a node has no native links,
   list it as unlinked and ask me for the order of work; record each answer as a log.md line
   "<date -u> | <CODE> | after <CODE> (agreed with the lead) | asked during setup" and cite
   that line as the edge's source.
5. Steps and columns. A node's steps are its direct sub-issues; an issue with no sub-issues
   gets ONE step, the issue itself (source "issue #N"). Step state: closed as COMPLETED = done;
   open with a linked open PR (closedByPullRequestsReferences), or open and labelled
   needs-decision = now; else todo. A sub-issue closed as NOT_PLANNED or DUPLICATE is dropped:
   leave it out of the steps and write "dropped: #N, not planned" in the node's note.
   Columns: a node's col = 1 + the largest col of what it waits on (0 if none). If the walk
   finds a cycle, STOP: do not loop, list the cycle (codes and issue numbers) and ask me which
   link is wrong.
6. Node state, first match wins (labels count only on OPEN issues):
   closed as NOT_PLANNED or DUPLICATE, or moved out of the milestone (a refresh sees that) =
   descoped (keep the node, "descoped": true, state "", "descoped <date>" in small); closed
   as COMPLETED = "ok"; labelled blocked-external or
   waiting on an open issue outside the milestone = "block"; it or an open step labelled
   needs-decision = "you"; any step now = "now"; every step done = "ok"; else "".
7. Asks: one per open needs-decision issue, its title the exact thing to say yes to ("Approve
   the store listing copy"), code = its node.
8. Moving: 8-12 rows from issues updated in the last 7 days (updatedAt), most important
   first, every "you" item included, each with owners (an array of owner ids), a one-line
   text and a "next". States: done | now | you | block.
9. Gauges: use only auto gauges (steps-done, needs-ok, moving, stopped; nodes-done if
   useful). Delete every sample gauge that has no real read behind it.
10. Lane eta lines and the eta table: use only dates the board or a team states, each
   labelled "est."; where none exists write "not estimable yet". A lane with fewer than 4
   dated items pads its 4 lines with "(no more items)". Never invent a date.
11. Milestone: title and subtitle from the milestone's title and description; kicker and
   sources in plain words; preparedBy = the lead.
12. Replace the sample data block in docs/cockpit/index.html with the real data. Keep the rest
   of the file byte-for-byte. Stamp milestone.refreshedAt from `date -u` and milestone.asOf
   from `date -u` plus the local time from `TZ=<TIMEZONE> date`, e.g.
   "Mon 2025-03-03 · 14:20 UTC (15:20 local)". None of the template's sample markers may
   remain; check.py compares each exactly: milestone.kicker "Sample milestone · fictional
   data", milestone.preparedBy "Release lead (sample)", an owners[].id "sample-launch-team",
   a gauges[].label "Staging env (sample)" or "Main branch (sample)".
13. Run python3 docs/cockpit/check.py. Fix every ERROR by correcting data, never by editing
   check.py. Fix every WARN you can by shortening words or correcting data; a WARN may stay
   only if clearing it would need invented data, and then list it in your report. Expected
   on set-up: a WARN that the committed version is the template, another milestone, or
   missing; the drop check starts with this set-up's commit.
14. Serve it in the BACKGROUND (so this turn can finish): python3 -m http.server 8080 --directory docs/cockpit
   (reuse it if something already serves docs/cockpit on 8080), and give me the URL and the PID to stop it.
15. Report: lanes, node count, edge count, steps done/total, every issue you could not place,
   every unlinked issue and the order I gave, every outside blocker, every dropped sub-issue,
   every relationship you skipped and why, and every WARN left.
16. Commit docs/cockpit/ (index.html, log.md, check.py, backups/) and nothing else, with the
   message "cockpit set-up <date -u>". check.py compares against the last commit to enforce
   "never drop a done step", so an uncommitted cockpit weakens the next check.

Rules: plain words in labels; every number from a read; no invented steps or dates; no
secrets, account ids, IP addresses, emails or customer data anywhere in the data.
```

## (b) Refresh

Run whenever something the decision-maker cares about changed, before each meeting with them,
or when asked to "update the cockpit". Expect 5-15 minutes and about 8 subagents for a 7-lane
cockpit; for one small change, prompt (d) is cheaper.

```text
Use the cockpit skill and refresh docs/cockpit/index.html for the milestone "<MILESTONE
NAME>" in <OWNER/REPO>. Follow its refresh procedure exactly: propose, verify, apply, check,
commit.

1. Inputs: read milestone.refreshedAt from the data block. Gather (a) the lines of
   docs/cockpit/log.md after that time, (b) board changes since then:
     gh issue list --repo <OWNER/REPO> --milestone "<MILESTONE NAME>" --state all
       --search "updated:>=<refreshedAt date, YYYY-MM-DD>" --limit 500
       --json number,title,state,stateReason,updatedAt,labels,url,parent,subIssues,blockedBy,blocking,closedByPullRequestsReferences
   (c) issues that may have LEFT the milestone (the read above cannot see them):
     gh issue list --repo <OWNER/REPO> --state all
       --search "updated:>=<refreshedAt date, YYYY-MM-DD>" --limit 500
       --json number,milestone,state,stateReason,updatedAt
   keeping only rows whose number is some node's "issue" and whose milestone is no longer
   "<MILESTONE NAME>"; and (d) the current UTC time from `date -u`. Read only these named
   sources; no recursive searches.
   Map every board row to its code through nodes[].issue (a node's own issue) or through a
   step's source "issue #N" (a sub-issue). A row that maps to no code is new work: a new node
   only if it has no parent in the milestone, else a new step of its parent's node.
2. Propose: start one read-only agent per group of 2-4 lanes. Each returns ONLY changes for
   its own lanes as JSON {nodes:[{code, state?, label?, small?, note?, steps?, descoped?,
   why}], lanes:[{code, sub?, eta?, why}], new_nodes:[{lane, code, issue, col, state, label,
   small, title, note, steps, why}]}, where every "why" cites the exact source line (log line with
   its time, issue or PR number). Apply the skill's board rules: a sub-issue is a step of its
   parent's node, never a new node; blocked-by ends map to their nodes; a blocker outside the
   milestone is a "waits on outside" note, not an edge; node-state precedence as in the skill
   (closed beats labels; labels count only on open issues); a sub-issue closed as NOT_PLANNED
   or DUPLICATE leaves the step list and is noted as dropped. A node's issue closed as
   NOT_PLANNED or DUPLICATE, or moved out of the milestone = descoped (keep the node). A new
   node records its issue in "issue". Reopened = keep the done step and add a step
   "Fix after reopen" in state now. A new dependency cycle: stop and report it.
3. Verify: for each proposal start a separate adversarial agent with the proposal and the
   same sources, told to break it: remove any claim no source shows, fix wrong numbers,
   revert any state flip without a receipt (now -> ok needs one), strip forbidden content
   (secrets, account ids, 12+ digit numbers, IP addresses, emails, customer data), enforce
   the length rules, restore every done step that a rewritten list dropped (a done step may
   be relabelled only if it keeps its source), drop no-op items.
4. Rebuild "moving" (8-12 rows, every item waiting on the decision-maker's OK included, each
   with a "next") and "eta" (every ETA labelled, never earlier than what it waits on, finished
   items "DONE <date time>") the same way: a builder, then an adversarial verifier.
5. Apply the verified changes to the data block only. Unknown codes are skipped and listed,
   never created implicitly. New nodes take the next free number and the next free column.
   If this is a structural change (new lane, new section), first copy index.html to
   docs/cockpit/backups/index-vNN.html.
6. Stamp milestone.asOf and milestone.refreshedAt from `date -u` (asOf also carries the
   decision-maker's local time, as before). Run python3 docs/cockpit/check.py until it prints
   OK.
7. Give me: the change log (node, lane, what changed, the source), anything a verifier
   removed and why, any WARN left, and two changed claims with their sources for me to
   spot-check.
8. Commit docs/cockpit/ and nothing else, with the message "cockpit refresh <date -u>".
   check.py compares against the last commit, so an uncommitted refresh weakens the next check.
```

## (c) Render check

Run after any structural change and before sharing the page with anyone new.

```text
Render-check docs/cockpit/index.html in a headless browser (Playwright). Do it from a
subagent so this context stays clean, and return only a pass/fail table.

1. If set-up's server already serves docs/cockpit on 8080, reuse it; otherwise start
   python3 -m http.server 8080 --directory docs/cockpit in the BACKGROUND and stop it by PID at
   the end. Open http://localhost:8080/.
2. At 1440 x 900: collect console messages (errors, and any "[cockpit]" warnings); check
   document.documentElement.scrollWidth <= window.innerWidth; click two different dots on
   the map and confirm each time that the detail panel (#dtl) shows that dot's code, its own
   step list and ring, "Waits on" / "Unblocks" buttons that open the named step, and that the
   URL ends in #CODE; focus a dot with Tab and press Enter, then Space. Wide-map dots are SVG
   g.hit[data-code] elements inside .mapwide.
3. At 390 x 844: confirm the map is replaced by the vertical stepper, there is no horizontal
   page scroll, and tapping two stepper rows updates the detail panel. Stepper rows are
   div.nd[data-code] inside .mapnarrow (the SVG is hidden at this width); a tap scrolls up to
   #dtl with a smooth scroll, so wait for it to settle before reading the panel.
4. Toggle the Theme button to dark and to light; confirm the text stays readable.
5. Stop the server. Report each check as PASS or FAIL with one line of evidence; for a FAIL,
   name the element and propose the smallest fix.
```

## (d) Add a lane or add a step

```text
Use the cockpit skill. In docs/cockpit/index.html:

ADD A LANE: add lane "<CODE> <NAME>" owned by <TEAM> (add the team to owners if missing),
sub "<ONE SHORT LINE>", with exactly 4 eta lines, each labelled "est.", "(low)", "done",
"needs your OK", "not estimable yet" or "(no more items)". Its first nodes come from these issues: <ISSUE
NUMBERS>. Place each node in the column after everything it waits on (read the native
blocked-by links), add edges for those links with a plain "why", and give every node a step
list with sources (an issue with no sub-issues gets one step, the issue itself) and its
issue number in "issue". Back up
index.html to docs/cockpit/backups/ first: a new lane is a structural change.

ADD A STEP: add a step to <NODE CODE> (or a new node in lane <CODE> if no existing node can
hold it): label "<LABEL>", sub "<DETAIL>", state <done|now|todo>, source "<ISSUE/PR/LOG LINE>".
A new node takes the next free number in the lane and the next free column after what it
waits on, and records its issue in "issue"; never renumber existing codes.

Then stamp asOf and refreshedAt from `date -u`, run python3 docs/cockpit/check.py until OK,
commit docs/cockpit/ with the message "cockpit change <date -u>", and tell me exactly what
changed.
```

## (e) Status in ten seconds

```text
Read docs/cockpit/index.html (the data block only) and give me the status in ten seconds,
for the decision-maker, in plain words, no ids beyond step codes:

1. Where we are: steps done / total, lanes done, and the honest target date (the latest
   relevant estimate, with its confidence).
2. Moving now: the 3 most important moving items, one line each.
3. Needs your OK: every ask and every "you" step, each as the exact thing to say yes to.
4. Stopped: anything in state block, with what unblocks it.
5. The long pole: the chain of steps that sets the launch date, as codes with arrows.

Say how old the page is (now minus milestone.refreshedAt, from `date -u`). If it is more than
a day old, say so first and offer to refresh. Never add a fact that is not in the data.
```

## (f) Log an event

The lead or any team member runs this the moment a step finishes, stops, needs a decision, or
an order of work is agreed. The next refresh reads these lines.

```text
Append ONE line to docs/cockpit/log.md, in the form
"<YYYY-MM-DD HH:MM UTC from date -u> | <STEP CODE> | <what happened, plain words> | <link or
pointer to the receipt>", for this event: <EVENT>. Take the time from `date -u`, never type
it. Do not touch index.html or any earlier line. Show me the line you added.
```
