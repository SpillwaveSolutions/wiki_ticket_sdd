# Changelog

## Unreleased

- **A branch's change to an item is no longer lost after repeated compaction.** Compaction took the time it wrote a snapshot as the time of the item's newest change. When main compacted twice after a branch changed an open item, the change counted as already folded, and the merged log ignored it. The line stays in the log until the next compaction, and in git history. Every version since 0.19 has this. Ported from harness-handoff 0.25.3 (SpillwaveSolutions/harness-handoff#248). An open item that an older version compacted twice keeps the wrong time in its snapshot until its branches merge; `compact.py --merge-check` reports a change that would be hidden.
- **Compaction no longer changes what a branch does to an open conflict.** The copy that compaction writes now stands at its snapshot's place, so copies from two compactions count once. A copy from an older version does not name its place. It is ignored beside a new copy of the same conflict, as after a merge, and counts when there is none.

## 0.24.14 — 2026-12-13

- **`worklog checkpoint` validates and appends a checkpoint.** One next action or one blocker, a full artifact link and revision, and a baseline revision with its smoke check. Two next actions are refused with "name one next action or one blocker", a bare number such as "PR #5" with "give the full link", and a credential with "remove the secret". A refusal writes nothing. The fold appends the record to `checkpoint_history` with the time and the worker. The record has no transcript field. A blocker with no link is refused with "link the authoritative record". A next action by someone other than the claim holder is refused with "claim held by {holder}".

- **`doc-verify` reads citation roots from config, and warns when it matches nothing.** `doc_verify.citation_roots` in `.work/config.yml` replaces the default folder list (`bin`, `tests`, `hooks`, `plugin`, `schema`, `docs`, `adapters`). With no setting, top-level directories git tracks are added to that default, so a repo whose code is in `src/` or `e2e/` is actually checked. A document that has a code fence or a `file:line` and still matches 0 citations is reported as `UNCITED`. That warning does not fail `--strict`. The banner `wiki-plan` publishes on a live page no longer contains an em dash.

- **`worklog close` refuses a parent with open children.** Closing (done or cancelled) an item whose children, or deeper descendants, are still `todo`, `in_progress`, or `blocked` exits non-zero, writes nothing, and lists each open descendant with its id, status, and title. `--force` closes it anyway; the children stay open and keep their parent link. `sync` passes `--force` when it mirrors a ticket the tracker already closed, so a remote close never turns into permanent drift.

- **The roadmap resolves archived prerequisites.** `render_roadmap` read only `todo.jsonl` and `done.jsonl`, so a `depends_on` target that retention had moved into `archive.jsonl` was listed as a bare id in "Blocked by", counted as blocked, and pushed a P2 item from Next to Later. Blockers now resolve against `todo + done + archive` folded together, so a shipped or cancelled prerequisite no longer blocks and a reopen after archival still does. Rows, counts, and `source_hash` still come from `todo + done` only. An id that resolves nowhere renders as `<id8> (missing)`.

## 0.24.13 — 2026-11-10

- **Installed scripts live in `bin/wiki-ticket/`, not `bin/`.** `worklog init` copies the CLI there, so a repo that already uses `bin/` for its own tools no longer picks up `fold.py`, `ulid.py`, `ia.py`, and the rest as siblings or as `PATH` commands. The command is `bin/wiki-ticket/worklog`. Re-run `/worklog:init` to upgrade: it re-copies the scripts and removes a `bin/<name>` left from 0.24.12 only when that file is still the stock script. A `bin/` file the repo owns is left alone, and `bin/` is removed only when nothing else is in it. `worklog uninstall` removes `bin/wiki-ticket/` and those same stock leftovers.


## 0.24.12 — 2026-09-19

- **CI can own ticket sync (#413).** `ticketing.sync_owner: ci` makes `worklog-post-merge` the syncer: it names the adapter (`WORKLOG_TICKET_ADAPTER`, since a runner cannot discover it), caches `.work/sync-state.json`, runs `worklog sync --push-only --force` with the bot token before rendering, and stages `.work/todo.jsonl` with the docs so the link events ride the derived-docs PR. A manual push sync in a CI-owned repo exits 1 without `--force`; `--report`, `--explain`, and `--pull-only` stay open; `session-doctor` notes the ownership. `ticketing.ci_dedupe_check: true` adds `worklog dedupe --dry-run --check` to every PR run (new `--check`: exit 1 on an agreed duplicate group), skipped when the token is absent. New helper `sync_dispatch.ticketing_config()`. This repository stays `sync_owner: human`.

- **Bot PRs use a maintainer PAT; the status bridge is gone (ADR-0011).** `worklog-compact` and `worklog-post-merge` open and merge their PRs with the `WORKLOG_BOT_PAT` secret (fine-grained, contents + pull-requests + issues read/write, one-year expiry; secret created 2026-09-19 with a one-year expiry, so rotate before 2026-09-19 of next year). `pull_request` and `push` checks now run natively on bot commits, so `plugin/scripts/associate-pr-checks.sh`, the `workflow_dispatch` wait, `actions: write`, `statuses: write`, and the `workflow_run` listener in `worklog-invariants` are deleted. Both bot workflows declare `permissions: contents: read` and fail at their first step when the secret is missing. Under the strict up-to-date policy a second open bot PR goes stale the moment the first merges, so each bot job closes every open `chore/compact-*` and `chore/post-merge-*` PR before regenerating from `main` (supersede, not rebase), and merges with `--delete-branch`. Post-merge skips its own PRs by branch prefix, which with a real identity is required rather than accidental. The `sync --report` step is no longer masked by `continue-on-error`; a drift finding reaches the PR comment, and a repo with no adapter gets no comment at all. An eviction-only compaction is titled `compact: evict to archive` instead of repeating last night's watermark.

This closes the plan `docs/plans/2026-09-19-review-v0-24-10-and-open-tickets.md` (epic #414): every workstream from the v0.24.10 review and issues #412 and #413 is merged. Live design docs regenerate after the tag through the design-docs skill in release mode; the freshness gate blocks the next release if that PR does not land.

## 0.24.11 — 2026-09-19

- **Release gate for design-doc freshness.** `doc-verify --strict` (repo-wide runs only, never the `--staged` hook) now reports `STALE` and fails when a live design doc's `git_hash` does not descend from the latest tag or when that tag has no freeze record in `docs/designs/` (either `<date>_<tag>-release.md` or the historical dated pair). Seven releases (v0.24.4 to v0.24.10) shipped with the live pair stamped at v0.24.3 because the regeneration step was prose. The release skill now spells out the `Agent` call and a completion check, and the live pair plus a freeze note for v0.24.10 land with this change.

- **`worklog init` writes `azure-pipelines.yml` for an Azure DevOps origin (#413).** Forge is detected from the origin remote (`dev.azure.com`, `*.visualstudio.com`); every other host keeps the GitHub Actions file. Same hook-only steps, existing file never overwritten, `uninstall` removes it. A contract test keeps the two templates' commands identical. The user guide gains a "CI wiring" section with the GitHub Actions to Azure Pipelines mapping table. Adapter and CI host are separate axes; no renderer, no forge override key.

- **Merge gate: read-only invariants workflow, no bypass actor, ADR-0011.** `worklog-invariants` now declares `permissions: contents: read`; it inherited repo-default write, and a commit status named `invariants` or `coverage` from any actor with `statuses: write` satisfies the ruleset (`integration_id` pinning is refused). The dead `User 41898282` bypass actor leaves `merge-when-green-ruleset.json` and the live ruleset. ADR-0011 supersedes ADR-0010, which still claimed Actions pushes derived files straight to `main`: bot PRs will use a maintainer PAT so `pull_request` checks run natively, and the status bridge is deleted in the follow-up PR.

- **`sync` no longer mints a duplicate ticket on a clone with no link memory (#412).** `observe_remote` already listed every remote ticket; it now keeps the marker-to-key map and `remembered_key` consults it as its third source after the log's `external.key` and the per-clone `last_pushed_key`, so the push is an update and the relink path records the missing link event with no extra API call. Colliding markers resolve to the `dedupe` survivor. A probe hit that is closed on the remote closes locally instead of pushing. When the listing fails and the clone has no push memory, creates are skipped for that run and the report says why. A deliberate `worklog unlink` is never undone by the probe. New: `worklog sync --explain <ULID>` prints which source answered and changes nothing; the report counts `relinked`, and a run that created tickets prints the `dedupe --dry-run` hint; `worklog adapter check` says when the clone has no push memory yet. Residual causes stay documented on `remembered_key`: a capped or lagging listing, or two syncers that both observe absence.

- **Retention no longer ping-pongs archived items.** The "already snapshotted" check folded `done.jsonl` alone, so every archived item looked changed on any active night, got a fresh snapshot back in `done.jsonl`, and was re-archived a period later next to its old line (v0.24.10 review P0; first evictions were due 2026-10-17). The check now folds `done.jsonl + archive.jsonl`; the archive is pruned of reopened items, items refreshed into `done.jsonl`, and older duplicate snapshots (newest `ev` wins). The FIFO cap counts only items with lines in `done.jsonl`, an unparseable `ts` takes no cap slot, a parent is not archived while a child is still in `done.jsonl` or open, a garbage line in `archive.jsonl` is dropped with a warning instead of crashing the nightly job, and ignored `retention:` values warn. `merge-check` folds the archive so an archived owner still blocks a duplicate link; an untracked `archive.jsonl` now counts as dirty. Spec §7 renumbered: evict is step 7, verify steps 8 and 9.

Live design docs for this release regenerate after the tag through the design-docs skill in release mode, and the freshness gate in `doc-verify --strict` blocks the next release if that PR does not land. The v0.24.10 pair and its freeze note landed in #440 with this release's changes. Bot-PR identity (#437) and CI-owned sync (#438) are complete but wait on the `WORKLOG_BOT_PAT` secret; they ship in the next release.

## 0.24.10 — 2026-09-02

- **Bot compact PRs land without a maintainer click.** GITHUB_TOKEN `pull_request` runs sit `action_required` (#403, #408). `workflow_dispatch` of worklog-invariants does run and produces check-runs on the SHA, but those check-runs do not appear on the PR (`statusCheckRollup` empty, BLOCKED on #408). Commit statuses named `invariants` and `coverage` do satisfy the merge-when-green ruleset (#408 merged that way, MERGE, 2 parents). compact.yml and post-merge.yml now dispatch, wait, then post those statuses via `plugin/scripts/associate-pr-checks.sh`. `statuses: write` added. Never squash (ADR-0008).

- **Nightly compact survives a missing archive.jsonl.** `git add .work/archive.jsonl` is fatal when retention has never evicted (runs 33369108436, 33482394234). The add is now guarded; missing archive is the designed default.

- **`merge-when-green` on an already-merged PR exits 0**, not 3. CLOSED still exits 3.

- **MIGRATE_MS matches MIGRATE_TS.** Was 1752883200000 (2025-07-19) while the timestamp said 2026-07-19. Now 1784419200000. Already-migrated ledger events keep their 2025 ULIDs; migrate is one-shot.

- **Retention.** Compaction archives closed items older than epic 730d / story 180d / task 90d (then FIFO cap 1000) into `.work/archive.jsonl`. Never deletes. Verify is `fold(todo+done+archive)`. `worklog show` still finds archived items; the roadmap does not. Plan: `docs/plans/2026-08-30-retention.md`.

- **post-merge.yml parses again.** The python heredoc that wrote the sync comment started at column 0, which YAML forbids inside `run: |`. GitHub rejected the file at L57 on 0295c50, so the PR-closed job never ran. The comment is now an indented `echo`/`cat` write still posted via `--body-file`.

- **Merge pipeline actually lands.** `worklog sync --report` is an alias of `--dry-run` (print drift, change nothing) — post-merge CI, the merge-green skill, and the spec all invoked a flag that did not exist. Compact and post-merge no longer `git push` main: GITHUB_TOKEN cannot bypass the merge-when-green ruleset (User 41898282 does not exempt the Actions installation token; Integration 15368 is 422). Both jobs open a PR and arm `gh pr merge --auto --merge`. post-merge has a concurrency group, verifies after `git add`, and posts the sync comment via `--body-file` (no literal `\\n`).

- **Positioning.** README Why leads with frozen plans and `git_hash` provenance, not the JSONL log or a graph-engineering identity claim. New section compares WikiTicket with beads, spec-kit / OpenSpec, and GitHub Projects. `docs/graph-engineering.md` is an essay, not the product thesis.

- **Truth hygiene.** Spec §5.3/§6 match fold.py and ADR-0007 (`ev` is a total order after dedupe; compaction watermark is per-item `snapshot.through`). `status-report` is shipped (§12, §18 step 10). Adapter exit 3 never auto-clears `external` (ADR-0004). HOSTS.md lists the live Cursor events; PORTS.md says both hook manifests nest under `hooks`. A plan is the why of a piece of work; an ADR is the why of a standing decision. New design freezes are a tag+hash+delta note, not a 250KB copy; existing dated copies stay frozen.

- **triggers: config block.** `worklog triggers <event>` is the dispatcher for when generation happens (`plan-capture`, `pr-open`, `pr-merge`, `release`, `status-report`). Skills read the command instead of hardcoding. `pr-merge` is honored in post-merge CI. `release.sync_docs` / `sync.push_on_capture` / `status.publish` are legacy fallbacks; this repo's config uses `triggers:` only.

- **OKF / second-brain write path evicted.** `bin/okf_write.py`, `plugin/scripts/brain_session.py`, the `worklog-session` skill, and `/worklog:session` are gone. Knowledge-tree writes live in [okf-plugin](https://github.com/SpillwaveSolutions/okf-plugin) and [second-brain-core](https://github.com/SpillwaveSolutions/second-brain-core). `docs/ONBOARDING.md` is a WikiTicket first-hour guide. ISOLATION / GROK_BOT / CURSOR / Deep Agents docs point there. `bin/session.py` stays (worklog session registry).

- **wiki-plan owns frozen-guard and render-hash skip.** `worklog wiki-plan` reads the ia-render manifest and the folded ledger and prints `{publish, skip, frozen_violations}`. Exit 1 on frozen source_hash drift — do not publish. A frozen page whose banner moved (new render_hash, matching source_hash) is in `publish`. wiki-publish skill runs the command instead of hashing files.

- **Native auto-merge when green (ADR-0010).** Required checks on `main` (`invariants`, `coverage`), merge-commit only (ADR-0008), `allow_auto_merge` on. `worklog-post-merge` regenerates roadmap/index after a green merge and posts `sync --report`. The poll loop is fallback. Release stamp, provenance-backfill, and item-close land as one PR.

- **Wiki ledger is JSONL, union-merge.** `.work/published.json` (a 308KB JSON dict with no merge strategy) is now `.work/published.jsonl`: append-only events, last-write-wins per key, `merge=union`. `worklog wiki-add` / `wiki-record` / `wiki-get` own the file; the wiki-publish skill must not hand-edit it. Leftover JSON migrates on first write with deterministic ULIDs (#392).

- **Compaction preserves open sync conflicts.** Snapshots are built from public fields, which stripped `_conflicts`; the nightly compact then verified the stripped form and silently dropped every open conflict. Compact now re-emits `conflict` events above each snapshot and verifies the private map too.
- **Write envelope, flock, monotonic ULIDs.** `worklog` byte-caps the whole encoded event (PIPE_BUF 4096), checks `os.write`, and holds `.work/.lock` across append so a concurrent compact cannot replace the inode mid-write. `ulid.new()` increments entropy inside the same millisecond so create-then-update cannot fold out of order.
- **Merge bootstrap self-heals.** SessionStart doctor writes `merge.ours.driver` and `core.hooksPath` (absolute in linked worktrees). `doctor --fix-wiring` does the same on demand; `init.sh` is worktree-aware.
- **Sync correctness.** Pull holds the since-cursor when ingest/conflict writes fail; `--keys` is forwarded to the adapter as a point query; `WORKLOG_TICKET_PROJECT` is exported from `ticketing.project` when unset. GitHub `to_line` emits a readable body (so remote body edits conflict instead of being clobbered) and warns at the 1000-issue listing cap.
- **Faster merge.** `merge-when-green` arms `gh pr merge --auto --merge` up front and polls at 60s as fallback. Never squash (ADR-0008).
- **Cursor port.** `cursor-hooks.json` paths resolve against the plugin root (`./hooks/scripts/...`). Host-parity test is a real unittest in CI. `.grok-plugin/marketplace.json` locksteps to 0.24.9.
- **Version lockstep 0.24.10.** Plugin manifests, `bin/worklog`, both skill trees, and the README marker all read 0.24.10.

Released with `trace-check --strict` gaps on historical work, plus this-wave items that are unplanned (no plan) and local-only (no external ticket). This-wave PR/commit links were recorded before the stamp. Reported and accepted rather than skipped silently. `doc-verify --strict` findings on frozen documents do not gate (ADR-0009). Live design docs regenerate after the tag.

## 0.24.9 — 2026-08-27

- **Push-only sync absorbs tracker-only tickets and closed-on-remote drift (#385).** `worklog sync` (including `--push-only`) lists remote tickets with no worklog marker as a first-class drift class and prints the `worklog adopt --system … --key …` repair. A linked ticket that is closed remotely while the log item is still open is closed locally (`worklog close`) instead of pushing the open state back over it. `worklog adopt` creates the log item, links it, and stamps the ULID marker so the next push updates. Docs: never `gh issue create` / `gh issue edit` on a worklog-managed tracker — child worktrees add via `worklog` or they do not file tracker issues.
- **Version lockstep 0.24.9.** Plugin manifests, `bin/worklog`, both skill trees, and the README marker all read 0.24.9.

Released with `trace-check --strict` gaps on historical work (none of it from this wave). Reported and accepted rather than skipped silently. `doc-verify --strict` findings on frozen documents do not gate (ADR-0009). Live design docs regenerate after the tag.

## 0.24.8 — 2026-08-26

- **Lost-link sync no longer mints a second ticket (#382).** Create-vs-update now uses `remembered_key`: folded `external.key` if present, otherwise `last_pushed_key` in gitignored `.work/sync-state.json`. A checkout that throws away an uncommitted `link` event updates the original ticket and `record_link` restores the folded pointer. `worklog unlink` clears `last_pushed_*` so a deliberate unlink still files fresh, including for closed items that must not be re-filed.
- **`worklog dedupe` collapses the extras #382 already minted (#383).** Groups by marker ULID, classifies agreed vs mixed-state conflicts, and with `--collapse-agreed` closes extras (pointer in the resolution, never deletes) and re-links the survivor. Default is dry-run. Same-title twins without a shared marker are low-confidence and never auto-collapsed.
- **Generated files stop conflicting on every concurrent branch (#381).** `.gitattributes` marks `docs/roadmap.md` and `docs/.index/**` `merge=ours` (named driver `git config merge.ours.driver true`, installed by `init.sh` and the commit hook). `pre-merge-commit` regenerates from the union-merged log and stages the result before the freshness gate, so the merge commit names both sides' work.
- **Version lockstep 0.24.8.** Plugin manifests, `bin/worklog`, both skill trees, and the README marker all read 0.24.8.

## 0.24.7 — 2026-08-25

- **Prompt companion pins.** `design-doc-prompt.md`, `code-walkthrough-prompt.md`, and `requirements-doc-prompt.md` now name the same versions as the skill table: `document-specialist` v3.2.2, `design-doc-mermaid` v1.1.1, `plantuml` v1.2.2, `google-docs-style` v1.1.4. PlantUML is leftover types only.
- **Design docs under `docs/design/` (singular) are classified.** `ia.py` matched only `docs/designs/` (plural), so consumer repos that follow the singular convention inventoried `design:0` with no warning and never wrote those files to the publish manifest (#377). Both paths now classify as `design`. The sidecar normalizer stamps `git_hash` from the commit that last touched the file when the artifact did not record one, so `ia-inventory --check` no longer blocks on `missing git_hash` after the path fix. `docs/project_notes/` is classified as `guide` so dated cut notes reach the index instead of vanishing.
- **`init.sh` installs `doc_verify.py`, `provenance.py`, and `hooks/session-end.sh`.** All three were present, wired, and dead — the pre-commit citation guard is a file-existence test, so a missing module looked like a pass, and the upgrade notes pointed `SessionEnd` at a path init never created (#344). The plugin manifest (Claude, Codex, Cursor) now wires `SessionEnd` too. `session-end.sh` reads the hook payload from stdin instead of a heredoc, so it actually ends the session.
- **Bot pushes to main now show up in check history.** The compact job already ran the suite before pushing (0.24.3). `worklog-invariants` now also listens on `workflow_run` of `worklog-compact`, which GitHub does fire for `GITHUB_TOKEN` pushes, so a broken compact commit is a red check on main instead of a silent one (#361).
- **Version lockstep 0.24.7.** Plugin manifests, `bin/worklog`, both skill trees, and the README marker all read 0.24.7.

Released with `trace-check --strict` gaps: 50 historical, plus four from this wave (three unplanned items have no plan link; the classify item does not own #377 because the sidecar-stamp item already does). Reported and accepted rather than skipped silently. `doc-verify --strict` findings on frozen documents do not gate (ADR-0009). Two live-doc drifts on `current_design_doc` (`ia.py` `_scalar` / `is_frozen` line numbers from this wave) — the live pair regenerates after the tag.

## 0.24.6 — 2026-08-24

- **Claude Code packaging pins.** Companion skills now point at the GitHub releases that actually install: `spillwave-documentation-marketplace` v0.2.1 (catalog at `.claude-plugin/marketplace.json` with GitHub source objects), `document-specialist` v3.2.2, `design-doc-mermaid` v1.1.1, `plantuml` v1.2.2, `google-docs-style` v1.1.4 (agents is a file array; hooks auto-discover). `ste100` stays v0.1.4. Claude Code can `plugin marketplace add SpillwaveSolutions/spillwave-documentation-marketplace` from GitHub without a local clone.
- **Version lockstep 0.24.6.** Plugin manifests, `bin/worklog`, both skill trees, and the README marker all read 0.24.6.

Released with `trace-check --strict` gaps on historical work (none of it from this wave). Reported and accepted rather than skipped silently. `doc-verify --strict` findings on frozen documents do not gate (ADR-0009); live design docs regenerate after the tag.

## 0.24.5 — 2026-08-24

- **Mermaid-first design docs.** Architecture docs, code walkthroughs, and requirements now require the Spillwave documentation suite: `document-specialist` v3.2.1 writes the prose (STE100 default; Google style only when named) and owns wireframes; `design-doc-mermaid` v1.1.0 is the default for flowchart, sequence, class, ER, state, C4, and component views; `plantuml` v1.2.1 is leftover types only (Salt wireframes, use case, timing, ArchiMate, nwdiag, WBS) and always PNG or SVG. Install from `spillwave-documentation-marketplace` v0.2.0.
- **Wiki vs Confluence diagrams.** GitHub wiki keeps fenced mermaid and uploads PlantUML images with the page. Confluence uploads images for both mermaid and PlantUML. A wiki page that points at a missing `docs/diagrams/*.png` is a publish defect.
- **Requirements prompt.** `design-docs` now ships `requirements-doc-prompt.md` for SRS and PRD, using the same companion skills as the design doc and walkthrough.
- **Hard bans in both voice packs.** No em dash. Do not start a sentence with So, That, Thus, or Hence.

Released with `trace-check --strict` gaps on historical work (none of it from this wave). Reported and accepted rather than skipped silently. `doc-verify --strict` findings on frozen documents do not gate (ADR-0009); live design docs regenerate after the tag.

## 0.24.4

- Three-host hooks: Codex + Cursor-native when Claude hooks exist.


## 0.24.3 — 2026-08-18

- **The Stop hook can see a log you already committed.** Its proof that a session recorded work was an *uncommitted* change to `.work/todo.jsonl`, so the rhythm the policy asks for — record first, then commit — erased the evidence and the session got blocked. `SessionStart` now stamps the commit the session began at into the session registry, and `Stop` diffs the log against that fixed point. The marker never moves on later heartbeats, and a missing or unresolvable marker falls back to `HEAD`, which is the behavior this hook has always had. Trade-off, taken deliberately: a session that pulls someone else's log changes now also reads as having recorded something — a missed nag, where the old direction refused to let a correct session finish its turn.
- **The nightly compaction job checks itself before it pushes.** A push made with the default `GITHUB_TOKEN` triggers no other workflow, so `worklog-invariants` never ran on the commit that job creates. `main` sat red for two days that way. The job now runs `hooks/pre-commit`, the merge-integrity check and the full suite first, so a bad compaction never lands. It still does not produce a run in `main`'s check history — only a credential that is not `GITHUB_TOKEN` can — and that residual gap stays tracked.
- **`--keys` is documented as what it is.** Sync scope is *open* ∪ *hash-dirty* ∪ `--keys`: the flag widens a run and can never narrow one. The help text and `docs/worklog-spec.md` now say so, including why no narrowing flag exists — a sync that skipped dirty items would leave the tracker further from the log, which is the drift `sync` exists to close. No behavior change.
- **Version lockstep repaired.** 0.24.2 bumped two of eight version sources; `plugin/plugin.json`, both plugin manifests, all fourteen skill frontmatters, `bin/worklog` and the README marker were left behind. All eight now agree.

Released with 50 `trace-check --strict` gaps across 29 items — missing PR, ticket and plan links on historical work, none of it from this wave. Reported and accepted rather than skipped silently.

## 0.24.2 — 2026-08-17

- **Cursor host.** `.cursor-plugin/plugin.json` (Cursor Plugins) plus `.cursor/rules/second-brain.mdc`. Docs: `docs/CURSOR.md`. `docs/GROK_BOT.md` now covers Grok Bot spawning Cursor cloud agents.

