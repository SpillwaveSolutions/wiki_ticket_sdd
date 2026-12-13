# Releases

_What shipped, with the frozen evidence for each release. Generated; do not edit._

## v0.24.14 — 2026-12-13

- Design: [[Design-Freeze-2026-12-13_v0.24.14-release]]
- Roadmap snapshot: [[Roadmap-2026-12-13_v0.24.14-release]]

## v0.24.13 — 2026-11-10

- Design: [[Design-Freeze-2026-11-10_v0.24.13-release]]
- Roadmap snapshot: [[Roadmap-2026-11-10_v0.24.13-release]]

## v0.24.12 — 2026-09-19

- Design: [[Design-Freeze-2026-09-19_v0.24.12-release]]
- Roadmap snapshot: [[Roadmap-2026-09-19_v0.24.12-release]]

## v0.24.11 — 2026-09-19

- Design: [[Design-Freeze-2026-09-19_v0.24.11-release]]
- Roadmap snapshot: [[Roadmap-2026-09-19_v0.24.11-release]]

## v0.24.10 — 2026-09-19

- Design: [[Design-Freeze-2026-09-19_v0.24.10-release]]
- Roadmap snapshot: [[Roadmap-2026-09-02_v0.24.10-release]]
- Shipped: Faster merge: auto-merge + post-merge CI
- Shipped: Enable auto-merge and required checks on main
- Shipped: Post-merge CI regenerates roadmap/index and reports sync drift
- Shipped: Batch ceremony PRs; ADR-0010 native auto-merge
- Shipped: Document ruleset bypass as github-actions[bot] user
- Shipped: Remove OKF write path and worklog-session skill from the plugin
- Shipped: Replace persona ONBOARDING.md with a real WikiTicket onboarding
- Shipped: worklog wiki-plan: frozen-guard and render-hash skip in code
- Shipped: triggers: config block for PR vs release generation
- Shipped: Truth hygiene: spec fold/watermark, adapters exit-3, HOSTS/PORTS, plan-vs-ADR, freeze cap
- Shipped: README positioning vs beads, spec-kit, GitHub Projects; demote graph-engineering essay
- Shipped: Implement worklog sync --report; land compact/post-merge via PR
- Shipped: Close published.jsonl item; triage five stale in_progress
- Shipped: MIGRATE_MS is a year off (decodes to 2025-07-19)
- Shipped: Retention: compact evicts old done.jsonl into an archive
- Shipped: post-merge.yml YAML invalid: python heredoc dedents to column 0
- Shipped: Bot-created compact PRs wait for workflow approval
- Shipped: compact.yml git add archive.jsonl is fatal when the file does not exist
- Shipped: Bot PR dispatch check-runs do not satisfy required checks
- Shipped: Release v0.24.10: merge pipeline, retention, bot PR landing

## v0.24.9 — 2026-08-27

- Roadmap snapshot: [[Roadmap-2026-08-27_v0.24.9-release]]
- Shipped: Release v0.24.9: absorb unmarked remotes and closed-on-remote

## v0.24.8 — 2026-08-26

- Roadmap snapshot: [[Roadmap-2026-08-26_v0.24.8-release]]
- Shipped: Release v0.24.8: stop sync dupes and generated-file merge fights
- Shipped: Sync must not mint a second ticket after git throws the link away (#382)
- Shipped: worklog dedupe: collapse agreed marker copies, report conflicts (#383)
- Shipped: Generated roadmap and IA must merge without a conflict (#381)

## v0.24.7 — 2026-08-25

- Roadmap snapshot: [[Roadmap-2026-08-25_v0.24.7-release]]
- Shipped: Bot pushes to main skip CI, so a broken main goes unnoticed (#361)
- Shipped: Align design-docs prompt companion pins
- Shipped: Stamp git_hash on frozen design sidecars so CI goes green (#377)
- Shipped: Release v0.24.7 silent-skip gates
- Shipped: Classify docs/design/ (singular) and project_notes as real doc types
- Shipped: init.sh copies doc_verify, provenance, and session-end.sh (#344)

## v0.24.6 — 2026-08-24

- Roadmap snapshot: [[Roadmap-2026-08-24_v0.24.6-release]]
- Shipped: Release v0.24.6 Claude Code packaging pins

## v0.24.5 — 2026-08-24

- Roadmap snapshot: [[Roadmap-2026-08-24_v0.24.5-release]]
- Shipped: Release v0.24.5 mermaid-first design docs

## v0.24.3 — 2026-08-18

- Design: [[Code-Walkthrough-2026-08-18_v0.24.3-release]]
- Design: [[Design-Doc-2026-08-18_v0.24.3-release]]
- Roadmap snapshot: [[Roadmap-2026-08-18_v0.24.3-release]]

## v0.23.0 — 2026-08-07

- Roadmap snapshot: [[Roadmap-2026-08-07_v0.23.0-release]]
- Shipped: doc-verify accepts a citation whose range is merely close
- Shipped: Compaction hides shipped work from the status report
- Shipped: Composite item ids write junk events on the non-resolving sync commands
- Shipped: The citation warning fires on every commit and can never clear
- Shipped: Cut v0.23.0 release

## v0.22.2 — 2026-08-06

- Roadmap snapshot: [[Roadmap-2026-08-06_v0.22.2-release]]
- Shipped: Sweep every test file for the mid-file runner block
- Shipped: Cut v0.22.2 release

## v0.22.1 — 2026-08-06

- Design: [[Code-Walkthrough-2026-08-06_v0.22.1-release]]
- Design: [[Design-Doc-2026-08-06_v0.22.1-release]]
- Roadmap snapshot: [[Roadmap-2026-08-06_v0.22.1-release]]
- Shipped: Plugin hooks never fired: the manifest was not wrapped
- Shipped: A test asserted the broken hook manifest shape
- Shipped: Cut v0.22.1 release
- Shipped: v0.22.1 doc sync: design doc + code walkthrough
- Shipped: v0.22.1 doc sync: user guide + README

## v0.22.0 — 2026-08-05

- Roadmap snapshot: [[Roadmap-2026-08-05_v0.22.0-release]]
- Shipped: Add native Codex plugin compatibility
- Shipped: Codex PR: regenerate the index so CI goes green
- Shipped: Ship the worklog hooks to Codex, not just the skills
- Shipped: Open the 0.22.0 changelog section and bump the version lockstep
- Shipped: Restore the file patterns in two skill descriptions
- Shipped: merge-rescue can invert an item's state
- Shipped: A stray main block hides seven dispatcher tests
- Shipped: Cut v0.22.0 release

## v0.21.0 — 2026-08-04

- Design: [[Code-Walkthrough-2026-08-04_v0.21.0-release]]
- Design: [[Design-Doc-2026-08-04_v0.21.0-release]]
- Roadmap snapshot: [[Roadmap-2026-08-04_v0.21.0-release]]
- Shipped: Cut v0.21.0 release
- Shipped: v0.21.0 doc sync: design doc + code walkthrough
- Shipped: v0.21.0 doc sync: user guide + README

## v0.20.0 — 2026-08-03

- Design: [[Code-Walkthrough-2026-08-03_v0.20.0-release]]
- Design: [[Design-Doc-2026-08-03_v0.20.0-release]]
- Roadmap snapshot: [[Roadmap-2026-08-03_v0.20.0-release]]
- Shipped: trace-check --strict ignores its own released-milestone scope (#291)
- Shipped: Frozen plan pages render a status-report banner that ignores the plan's own status (#292)
- Shipped: Cut release v0.20.0

## v0.19.1 — 2026-08-02

- Design: [[Code-Walkthrough-2026-08-02_v0.19.1-release]]
- Design: [[Design-Doc-2026-08-02_v0.19.1-release]]
- Roadmap snapshot: [[Roadmap-2026-08-01_v0.19.1-release]]
- Shipped: Cut release v0.19.1
- Shipped: Run the v0.19.1 release doc sync
- Shipped: Run the v0.19.1 release doc sync

## v0.19.0 — 2026-08-01

- Roadmap snapshot: [[Roadmap-2026-08-01_v0.19.0-release]]
- Shipped: Cut release v0.19.0

## v0.18.0 — 2026-07-29

- Design: [[Code-Walkthrough-2026-07-29_v0.18.0-release]]
- Design: [[Design-Doc-2026-07-29_v0.18.0-release]]
- Roadmap snapshot: [[Roadmap-2026-07-29_v0.18.0-release]]
- Shipped: Add an external-key ownership map to the fold (#227)
- Shipped: Stop sync from pushing a ticket that two items claim (#228)
- Shipped: Update the mirrored copies, the docs and the changelog (#229)
- Shipped: Refuse a duplicate external key when linking (#230)
- Shipped: Keep sync's automatic linking from ever aborting a run (#231)
- Shipped: Make undoing or moving a link actually re-push (#232)
- Shipped: Add a command to undo a link (#233)
- Shipped: GitHub adapter can file duplicate issues when rate-limited mid-create (#235)
- Shipped: Release v0.18.0

## v0.17.1 — 2026-07-28

- Design: [[Code-Walkthrough-2026-07-28_v0.17.1-release]]
- Design: [[Design-Doc-2026-07-28_v0.17.1-release]]
- Roadmap snapshot: [[Roadmap-2026-07-28_v0.17.1-release]]
- Shipped: close/update silently corrupt log when given an item-id prefix instead of the full ULID (#123)
- Shipped: Accept an absolute core.hooksPath in the doctor checks (#209)
- Shipped: Regression tests for id-prefix resolution (#210)
- Shipped: Resolve work-item id prefixes in close and update
- Shipped: Close out stale work-log bookkeeping (#211)
- Shipped: Remove two abandoned git worktrees (#212)
- Shipped: Release v0.17.1

## v0.17.0 — 2026-07-27

- Design: [[Code-Walkthrough-2026-07-27_v0.17.0-release]]
- Design: [[Design-Doc-2026-07-27_v0.17.0-release]]
- Roadmap snapshot: [[Roadmap-2026-07-27_v0.17.0-release]]
- Shipped: Release v0.17.0 (#203)

## v0.16.1 — 2026-07-26

- Roadmap snapshot: [[Roadmap-2026-07-26_v0.16.1-release]]
- Shipped: Release v0.16.1

## v0.16.0 — 2026-07-26

- Design: [[Code-Walkthrough-2026-07-26_v0.16.0-release]]
- Design: [[Design-Doc-2026-07-26_v0.16.0-release]]
- Roadmap snapshot: [[Roadmap-2026-07-26_v0.16.0-release]]
- Shipped: Release v0.16.0 (#184)
- Shipped: Backfill trace-check evidence gaps (311 historical items) (#185)

## v0.15.1 — 2026-07-25

- Roadmap snapshot: [[Roadmap-2026-07-25_v0.15.1-release]]
- Shipped: Cut v0.15.1 release (#183)

## v0.15.0 — 2026-07-25

- Design: [[Code-Walkthrough-2026-07-25_v0.15.0-release]]
- Design: [[Design-Doc-2026-07-25_v0.15.0-release]]
- Roadmap snapshot: [[Roadmap-2026-07-25_v0.15.0-release]]
- Shipped: Cut v0.15.0 release (#181)

## v0.14.0 — 2026-07-24

- Design: [[Code-Walkthrough-2026-07-24_v0.14.0-release]]
- Design: [[Design-Doc-2026-07-24_v0.14.0-release]]
- Roadmap snapshot: [[Roadmap-2026-07-24_v0.14.0-release]]
- Shipped: Cut v0.14.0 release (#140)

## v0.13.0 — 2026-07-23

- Design: [[Code-Walkthrough-2026-07-23_v0.13.0-release]]
- Design: [[Design-Doc-2026-07-23_v0.13.0-release]]
- Roadmap snapshot: [[Roadmap-2026-07-23_v0.13.0-release]]
- Shipped: Cut v0.13.0 release
- Shipped: Backfill missing 0.13.0 changelog entries (process gap)

## v0.12.1 — 2026-07-21

- Design: [[Code-Walkthrough-2026-07-21_v0.12.1-release]]
- Design: [[Design-Doc-2026-07-21_v0.12.1-release]]
- Roadmap snapshot: [[Roadmap-2026-07-21_v0.12.1-release]]
- Shipped: Close verb leaves remote taxonomy labels stale; next pull re-ingests them, reverting local reclassify-then-close (LWW on remote rev) (#76)
- Shipped: Cut v0.12.1: stamp CHANGELOG, snapshot roadmap, tag, GitHub release, publish

## v0.12.0 — 2026-07-21

- Design: [[Code-Walkthrough-2026-07-21_v0.12.0-release]]
- Design: [[Design-Doc-2026-07-21_v0.12.0-release]]
- Roadmap snapshot: [[Roadmap-2026-07-21_v0.12.0-release]]
- Shipped: Pull sync drops taxonomy: sync_dispatch INGEST_FIELDS lacks level/kind/milestone — remote taxonomy edits silently not ingested (#62)
- Shipped: No reopen CLI: fold supports reopen but worklog has no subcommand; update --status todo leaks stale resolution (#63)
- Shipped: sync.conflict_policy local-wins/remote-wins documented in config but never read by dispatcher — implement or descope (#64)
- Shipped: Cut v0.12.0: stamp CHANGELOG, snapshot roadmap, tag, GitHub release, publish (first release exercising design-docs doc-sync) (#74)

## v0.11.0 — 2026-07-19

- Design: [[Code-Walkthrough-2026-07-19_v0.11.0-release]]
- Design: [[Design-Doc-2026-07-19_v0.11.0-release]]
- Roadmap snapshot: [[Roadmap-2026-07-19_v0.11.0-release]]
- Shipped: Cut v0.11.0: stamp lockstep versions + CHANGELOG, snapshot roadmap, tag, GitHub release, publish

## v0.10.0 — 2026-07-19

- Roadmap snapshot: [[Roadmap-2026-07-19_v0.10.0-release]]
- Shipped: Cut v0.10.0
- Shipped: Daily status report 2026-07-19

## v0.9.0 — 2026-07-19

- Roadmap snapshot: [[Roadmap-2026-07-19_v0.9.0-release]]
- Shipped: Cut v0.9.0

## v0.8.0 — 2026-07-19

- Roadmap snapshot: [[Roadmap-2026-07-19_v0.8.0-release]]
- Shipped: Cut v0.8.0

## v0.7.0 — 2026-07-19

- Roadmap snapshot: [[Roadmap-2026-07-19_v0.7.0-release]]
- Shipped: Cut v0.7.0: stamp CHANGELOG, snapshot roadmap, tag, GitHub release, publish

## v0.6.0 — 2026-07-19

- Roadmap snapshot: [[Roadmap-2026-07-19_v0.6.0-release]]

## v0.5.0 — 2026-07-18

- Roadmap snapshot: [[Roadmap-2026-07-18_v0.5.0-release]]

