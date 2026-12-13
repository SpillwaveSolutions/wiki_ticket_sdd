#!/usr/bin/env python3
"""doc_verify.py -- check a generated document's code citations against the
commit it was written against (#294).

The v0.20.0 doc sync measured a 46% error rate on design-doc line citations:
12 of 26 stale. One of the wrong claims had been INTRODUCED while hand-fixing
the previous wrong claim. Correcting prose by hand without a check relocates
the error rather than removing it.

Checking against HEAD would be the obvious design and it is the wrong one.
HEAD moves; a frozen document is ALLOWED to age. Resolving citations at the
document's own `git_hash` instead separates two things that today look
identical:

  FABRICATED -- wrong even in the tree the author had open. A defect.
  DRIFT      -- right then, and the code has moved since. Not a defect for a
                frozen doc; a defect for one claiming to describe HEAD.

Today they are indistinguishable, so all 26 look equally suspect and nobody
triages them.

NEVER falls back to HEAD when a document is unstamped or its commit cannot be
resolved. That fallback is bug #294 with extra steps: it would report drift as
fabrication and quietly re-introduce the "checked against the wrong tree"
failure this module exists to end.
"""
import ast
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ia  # noqa: E402

# The citation forms that actually occur in this repo's design docs. Ranges
# use an EN-DASH, not a hyphen -- a regex written for "-" matches nothing.
# Roots default to the folders this repo cites. A repo whose code lives
# elsewhere (src/, e2e/, scripts/) sets doc_verify.citation_roots, or, with
# no setting, the top-level folders git tracks are added to the default.
DEFAULT_ROOTS = ("bin", "tests", "hooks", "plugin", "schema", "docs", "adapters")
_PATH = r"(?:%s)/[\w./-]+" % "|".join(DEFAULT_ROOTS)
_DASH = r"[–—-]"

CITE_RANGE = re.compile(
    r"(?P<path>%s)`?"                      # bin/wiki-ticket/fold.py
    r"(?:\s*%s\s*(?P<symbol>[\w.]+)\(\))?" # — apply_watermark()
    r"[`,\s]*lines?\s+"
    r"(?P<start>\d+)\s*%s\s*(?P<end>\d+)" % (_PATH, _DASH, _DASH))

CITE_ONE = re.compile(r"(?P<path>%s):(?P<line>\d+)" % _PATH)

# (`ia_graph.ticket_body()`, lines 302–357) -- module, not path. Resolved
# against bin/<module>.py, which is where every such symbol lives here.
CITE_SYMBOL = re.compile(
    r"`(?P<module>[a-z_][\w]*)\.(?P<symbol>[\w]+)\(\)`,?\s*lines?\s+"
    r"(?P<start>\d+)\s*%s\s*(?P<end>\d+)" % _DASH)

LIVE_DOCS = ("current_design_doc.md", "current_code_walkthrough.md")
DESIGNS_DIR = "docs/designs"
# A release leaves one of these behind for its tag: the skill's single
# freeze note, or the historical dated pair (v0.21.0 to v0.24.3).
FREEZE_FORMS = ("_{tag}-release.md", "_{tag}-release_design_doc.md")


def _git(*args):
    try:
        p = subprocess.run(["git", *args], capture_output=True, text=True)
    except OSError:
        return None
    return p.stdout if p.returncode == 0 else None


def is_shallow():
    return (_git("rev-parse", "--is-shallow-repository") or "").strip() == "true"


def resolvable(sha):
    """Is this commit actually in the clone? Squash-merges and shallow
    checkouts both produce a stamp naming a commit nobody has."""
    return _git("cat-file", "-e", "%s^{commit}" % sha) is not None


def latest_tag():
    """Highest version tag in this clone, or None when there is none."""
    for t in (_git("tag", "--sort=-v:refname") or "").splitlines():
        if t.strip():
            return t.strip()
    return None


def freeze_record(tag, designs_dir=DESIGNS_DIR):
    """Path of the freeze record for `tag` in either form, or None."""
    try:
        names = sorted(os.listdir(designs_dir))
    except OSError:
        return None
    for n in names:
        for form in FREEZE_FORMS:
            if n.endswith(form.format(tag=tag)):
                return os.path.join(designs_dir, n)
    return None


def freshness(records, tag=None, designs_dir=DESIGNS_DIR):
    """Live-doc freshness: the release gate the v0.24.10 review asked for.

    Seven releases shipped with the live pair still stamped at v0.24.3
    because the regeneration step was prose nobody checked. Two facts make
    it checkable: each live doc's `git_hash` must descend from (or be) the
    latest tag, and that tag must have a freeze record in docs/designs/
    whose front matter names it. Findings are `stale`, live, and gate
    --strict. No tag in the clone means nothing to compare: []. Never
    resolves against HEAD (same rule as the rest of this module).
    """
    tag = tag or latest_tag()
    if not tag:
        return []
    findings = []
    live = {k: r for k, r in records.items()
            if (r.get("source") or "").endswith(LIVE_DOCS)}
    for key in sorted(live):
        rec, src = live[key], live[key]["source"]
        sha = rec.get("git_hash")
        if not sha or not resolvable(sha):
            findings.append({"doc": key, "source": src, "verdict": "stale",
                             "live": True,
                             "detail": "git_hash %s is missing or not in this "
                                       "clone" % ((sha or "(unstamped)")[:9])})
            continue
        if _git("merge-base", "--is-ancestor", tag, sha) is None:
            findings.append({"doc": key, "source": src, "verdict": "stale",
                             "live": True,
                             "detail": "git_hash %s predates tag %s; regenerate "
                                       "with the design-docs skill in release "
                                       "mode" % (sha[:9], tag)})
    path = freeze_record(tag, designs_dir)
    if path is None:
        findings.append({"doc": "design-freeze", "source": designs_dir,
                         "verdict": "stale", "live": True,
                         "detail": "no freeze record for %s in %s "
                                   "(<date>_%s-release.md)" % (tag, designs_dir, tag)})
    else:
        with open(path, encoding="utf-8") as fh:
            head = fh.read(4000)
        if tag not in head:
            findings.append({"doc": "design-freeze", "source": path,
                             "verdict": "stale", "live": True,
                             "detail": "freeze record does not name %s" % tag})
    return findings


def _at(sha, path, _cache={}):
    """File content at a commit, or None when the path did not exist.

    Keyed on the working directory as well as (sha, path). Symbolic refs are
    not unique across repositories -- caching "HEAD" globally returns one
    repo's file for another's, which is exactly the class of wrong-tree
    answer this module exists to prevent. Callers should resolve HEAD to a
    real sha anyway; this is the second line of defence.
    """
    key = (os.getcwd(), sha, path)
    if key not in _cache:
        _cache[key] = _git("show", "%s:%s" % (sha, path))
    return _cache[key]


def _configured_roots(config_path=".work/config.yml"):
    """citation_roots under a doc_verify: block, or None when unset.

    A comma-separated scalar, the same shape the rest of this tree uses for
    a short list in config.yml. An explicit list replaces the default; it
    does not union with it.
    """
    try:
        with open(config_path, encoding="utf-8") as fh:
            lines = fh.read().splitlines()
    except OSError:
        return None
    inside = False
    for raw in lines:
        line = raw.split("#", 1)[0].rstrip()
        if not line.strip():
            continue
        if not line[0].isspace():
            inside = line.strip().startswith("doc_verify:")
            continue
        if not inside:
            continue
        m = re.match(r"\s+citation_roots\s*:\s*(.*)", line)
        if not m:
            continue
        roots = [p.strip().strip("/") for p in m.group(1).split(",") if p.strip()]
        return roots or None
    return None


def _tracked_top_dirs():
    """Top-level directories git tracks at HEAD, or [] outside a repo."""
    out = _git("ls-tree", "-d", "--name-only", "HEAD")
    if not out:
        return []
    return [n.strip() for n in out.splitlines() if n.strip() and not n.startswith(".")]


def citation_roots(config_path=".work/config.yml"):
    """Folders a citation path may start with, default first."""
    configured = _configured_roots(config_path)
    if configured:
        return tuple(configured)
    roots = list(DEFAULT_ROOTS)
    for name in _tracked_top_dirs():
        if name not in roots:
            roots.append(name)
    return tuple(roots)


def _patterns(roots):
    path = r"(?:%s)/[\w./-]+" % "|".join(re.escape(r) for r in roots)
    cite_range = re.compile(
        r"(?P<path>%s)`?"
        r"(?:\s*%s\s*(?P<symbol>[\w.]+)\(\))?"
        r"[`,\s]*lines?\s+"
        r"(?P<start>\d+)\s*%s\s*(?P<end>\d+)" % (path, _DASH, _DASH))
    cite_one = re.compile(r"(?P<path>%s):(?P<line>\d+)" % path)
    return cite_range, cite_one


def looks_cited(text):
    """True when the prose looks like it cites code and a 0-match is a miss.

    A code fence, or a file:line that the path roots did not accept. A
    document full of fences that matches nothing used to pass --strict.
    """
    if "```" in text:
        return True
    return bool(re.search(r"(?:^|[\s`(])[\w.@/-]+:\d+", text))


def citations(text, roots=None):
    """-> list of {path, symbol, start, end}. Deduped; order preserved."""
    out, seen = [], set()
    cite_range, cite_one = _patterns(roots or citation_roots())

    def add(path, symbol, start, end):
        k = (path, symbol, start, end)
        if k not in seen:
            seen.add(k)
            out.append({"path": path, "symbol": symbol,
                        "start": int(start), "end": int(end)})

    for m in cite_range.finditer(text):
        add(m.group("path"), m.group("symbol"), m.group("start"), m.group("end"))
    for m in CITE_SYMBOL.finditer(text):
        path = "bin/%s.py" % m.group("module")
        add(path, m.group("symbol"), m.group("start"), m.group("end"))
    for m in cite_one.finditer(text):
        add(m.group("path"), None, m.group("line"), m.group("line"))
    return out


def _defined_at(src, symbol):
    """First line of `symbol`'s definition in `src`, or None if unknowable.

    None means "do not judge": the file is not Python, does not parse at that
    commit, or the name is defined more than once (a method on two classes,
    a redefinition under a version guard). Those cases fall back to the
    substring check rather than guessing, because a wrong ACCUSATION here is
    worse than a missed one -- this tool's whole value is that a finding is
    worth acting on.
    """
    try:
        tree = ast.parse(src)
    except (SyntaxError, ValueError):
        return None
    hits = [n for n in ast.walk(tree)
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef,
                              ast.ClassDef)) and n.name == symbol]
    return hits[0].lineno if len(hits) == 1 else None


def _check_one(cite, sha, head):
    """-> (verdict, detail). Verdicts: ok | fabricated | drift.

    `head` is a resolved sha, never the symbolic ref: a symbolic ref caches
    badly and, worse, reads differently depending on where the process is
    standing.
    """
    body = _at(sha, cite["path"])
    if body is None:
        return "fabricated", "path did not exist at %s" % sha[:9]
    lines = body.split("\n")
    if cite["end"] > len(lines):
        return ("fabricated",
                "cites line %d of a %d-line file" % (cite["end"], len(lines)))
    if cite["symbol"]:
        window = "\n".join(lines[cite["start"] - 1:cite["end"]])
        if cite["symbol"] not in window:
            return ("fabricated",
                    "%s() is not in lines %d-%d at that commit"
                    % (cite["symbol"], cite["start"], cite["end"]))
        # Appearing SOMEWHERE in the window is too weak on its own. A range
        # that begins in the wrong place still passes it, so the reader is
        # sent to a window that is not the definition -- `compact()` cited at
        # 165-173 when it begins at 143 read as fine for three releases. The
        # v0.22.1 regeneration found six citations wrong this way, every one
        # reported ok.
        #
        # Only the START is judged. The end is where the author chose to stop
        # quoting, and citing a slice of a long function is legitimate; nine
        # of the ranges measured overshot by exactly one line, the blank after
        # the body, which is how people write citations and not an error worth
        # a finding. Checking the start caught every genuinely misleading case
        # in the measured set and produced no false positives.
        defined = _defined_at(body, cite["symbol"])
        if defined is not None and defined != cite["start"]:
            return ("fabricated",
                    "%s() begins at line %d, not %d, at that commit"
                    % (cite["symbol"], defined, cite["start"]))
    # Correct when written. Has it moved since?
    head_body = _at(head, cite["path"])
    if head_body is None:
        return "drift", "file no longer exists at HEAD"
    hl = head_body.split("\n")
    if cite["end"] > len(hl):
        return "drift", "file is now only %d lines" % len(hl)
    if cite["symbol"]:
        if cite["symbol"] not in "\n".join(hl[cite["start"] - 1:cite["end"]]):
            return "drift", "%s() has moved since" % cite["symbol"]
        # Same reasoning as above, one tree later: correct when written, and
        # the definition has since slid to a different line.
        now = _defined_at(head_body, cite["symbol"])
        if now is not None and now != cite["start"]:
            return "drift", ("%s() now begins at line %d, not %d"
                             % (cite["symbol"], now, cite["start"]))
    return "ok", ""


def staged_docs():
    """Markdown files this commit actually touches, or None outside a commit.

    None and an empty set mean different things and the caller must not
    conflate them: None is "no staged set to speak of, check everything",
    empty is "this commit touches no documents, check nothing".
    """
    out = _git("diff", "--cached", "--name-only", "--diff-filter=ACMR")
    if out is None:
        return None
    return {p for p in out.split("\n") if p.strip().endswith(".md")}


def verify(records=None, strict=False, only=None):
    """-> (findings, summary). A finding is a dict; summary counts verdicts.

    `strict` only changes the EXIT policy of the caller, never the analysis:
    drift on a live doc (one claiming to describe HEAD) is a failure, drift
    on a frozen doc is information.

    `only` restricts the check to a set of source paths. The repo-wide run
    is the right default for a release gate and the wrong one for a commit
    hook: every finding here lives in a FROZEN document, which policy says
    stays frozen, so the hook warned on every commit forever no matter what
    it touched. A warning that always fires is one people learn to scroll
    past, which costs more than it catches -- the hook's own comment already
    said it "reports on documents this commit may not touch".
    """
    if records is None:
        records = ia.build_records()
    if only is not None:
        records = {k: r for k, r in records.items()
                   if r.get("source") in only}
    shallow = is_shallow()
    # Resolve once: a symbolic ref is not a stable cache key and reads
    # differently depending on where the process is standing.
    head = (_git("rev-parse", "HEAD") or "HEAD").strip()
    findings, summary = [], {"ok": 0, "fabricated": 0, "drift": 0,
                             "unstamped": 0, "unresolvable": 0, "docs": 0,
                             "stale": 0, "uncited": 0}
    for key in sorted(records):
        rec = records[key]
        src = rec.get("source")
        if not src or not src.endswith(".md") or not os.path.exists(src):
            continue
        with open(src, encoding="utf-8") as fh:
            text = fh.read()
        cites = citations(text)
        if not cites:
            if looks_cited(text):
                summary["uncited"] += 1
                findings.append({
                    "doc": key, "source": src, "verdict": "uncited",
                    "detail": "code fences or file:line text, and 0 citations "
                              "matched; set doc_verify.citation_roots"})
            continue
        summary["docs"] += 1
        sha = rec.get("git_hash")
        if not sha:
            summary["unstamped"] += 1
            findings.append({"doc": key, "source": src, "verdict": "unstamped",
                             "detail": "%d citation(s) not verifiable"
                                       % len(cites)})
            continue
        if shallow or not resolvable(sha):
            summary["unresolvable"] += 1
            findings.append({"doc": key, "source": src,
                             "verdict": "unresolvable",
                             "detail": "commit %s is not in this clone%s"
                                       % (sha[:9],
                                          " (shallow)" if shallow else "")})
            continue
        live = src.endswith(LIVE_DOCS)
        # Can this document still be fixed? Two different questions, and
        # conflating them is bug #345:
        #   live     -- does it CLAIM to describe HEAD? decides drift.
        #   editable -- may it be corrected at all? decides fabrication.
        # A frozen document is normally neither, but `only` means this run is
        # scoped to one commit, so every document in it is being written right
        # now. That is the single moment a frozen doc is still editable, and
        # the gate has to bite exactly there or never.
        # `doc_type` is absent on the partial records callers hand-build; an
        # unclassified document is not one the freeze rule protects.
        editable = only is not None or not (
            rec.get("doc_type") and ia.is_frozen(rec))
        for c in cites:
            verdict, detail = _check_one(c, sha, head)
            summary[verdict] += 1
            if verdict == "ok":
                continue
            findings.append({
                "doc": key, "source": src, "verdict": verdict,
                "live": live, "editable": editable, "detail": detail,
                "cite": "%s%s lines %d-%d" % (
                    c["path"], " %s()" % c["symbol"] if c["symbol"] else "",
                    c["start"], c["end"])})
    # Repo-wide runs only: a --staged commit hook must not fail every commit
    # between a tag and the doc PR that follows it.
    if only is None:
        fresh = freshness(records)
        summary["stale"] += len(fresh)
        findings.extend(fresh)
    return findings, summary


def failing(findings):
    """What --strict exits 1 on: a defect in a document that can still be
    fixed. Drift fails on a doc claiming to describe HEAD; fabrication fails
    on a doc that is editable.

    "Fabrication anywhere" was the obvious rule and it was un-passable (#345).
    The freeze rule forbids editing a published design doc; --strict demanded
    it; 48 fabrications sat in frozen dated design pairs in this repo with no
    legal way to clear one. A gate nobody can pass is a gate nobody runs.

    Scoping by editability rather than by freeze state keeps the gate's teeth
    where they matter. The commit that CREATES a frozen document is scoped
    (`--staged`), so its citations are still checked strictly -- and that is
    the only moment they could have been corrected anyway. Afterwards the
    document is history: the errors stay, reported every run, and the current
    pair names them for readers. That is what the 0.20.0 notes already
    promised in prose; this makes the code agree.
    """
    return [f for f in findings
            if (f["verdict"] == "fabricated" and f.get("editable"))
            or (f["verdict"] == "drift" and f.get("live"))
            or f["verdict"] == "stale"]


def report(findings, summary):
    by_doc = {}
    for f in findings:
        by_doc.setdefault(f["doc"], []).append(f)
    for doc in sorted(by_doc):
        print(doc)
        for f in by_doc[doc]:
            if f["verdict"] in ("unstamped", "unresolvable", "stale", "uncited"):
                print("  %-12s %s" % (f["verdict"].upper(), f["detail"]))
            else:
                # Say which findings the gate will act on. Without this the
                # frozen ones read as an un-passable --strict rather than as
                # the historical record they are (#345).
                frozen = (f["verdict"] == "fabricated"
                          and not f.get("editable"))
                print("  %-12s %s — %s%s"
                      % (f["verdict"].upper(), f["cite"], f["detail"],
                         " [frozen record — reported, not gated]"
                         if frozen else ""))
    print("doc-verify: %d citation(s) ok, %d fabricated, %d drifted "
          "across %d document(s); %d unstamped, %d unresolvable, %d stale, "
          "%d uncited"
          % (summary["ok"], summary["fabricated"], summary["drift"],
             summary["docs"], summary["unstamped"], summary["unresolvable"],
             summary.get("stale", 0), summary.get("uncited", 0)))
    stuck = len([f for f in findings if f["verdict"] == "fabricated"
                 and not f.get("editable")])
    if stuck:
        print("doc-verify: %d fabrication(s) are in frozen documents and "
              "cannot be corrected; they are reported every run and never "
              "gate --strict (ADR-0009)" % stuck)


if __name__ == "__main__":
    f, s = verify()
    report(f, s)
    if "--strict" in sys.argv and failing(f):
        sys.exit(1)
