#!/usr/bin/env python3
"""checkpoint.py -- validate one checkpoint before it is appended.

The refusal strings are the requirement's and stay as written. A refusal
stores nothing: the caller must not append when build() raises Refused.
The record has no transcript field. History is a list the fold appends to.
"""
import re

_FULL_REV = re.compile(r"^[0-9a-fA-F]{40}$|^[0-9a-fA-F]{64}$")
_BARE = re.compile(r"(?i)^(?:pr\s*)?#?\d+$")
_SECRET = re.compile(
    r"("
    r"\b(?:ghp|gho|ghu|ghs|github_pat)_[A-Za-z0-9_]{8,}"
    r"|-----BEGIN [A-Z ]*PRIVATE KEY-----"
    r"|\bsk-[A-Za-z0-9]{10,}"
    r"|\bxox[baprs]-[A-Za-z0-9-]{8,}"
    r"|\bAKIA[0-9A-Z]{16}\b"
    r"|(?:api[_-]?key|password|secret|token)\s*[:=]\s*\S{6,}"
    r")",
    re.IGNORECASE,
)


class Refused(Exception):
    """The write is refused. args[0] is the phrase the requirement names."""


def _strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for v in value.values():
            yield from _strings(v)
    elif isinstance(value, (list, tuple)):
        for v in value:
            yield from _strings(v)


def _full_link(value):
    if not isinstance(value, str):
        return False
    text = value.strip()
    if not text or _BARE.match(text):
        return False
    return text.startswith("https://") or text.startswith("http://")


def _full_rev(value):
    return isinstance(value, str) and bool(_FULL_REV.match(value.strip()))


def build(actions, blockers, url, sha, baseline_revision, baseline_command,
          baseline_result, baseline_detail, baseline_ran_at, blocker_link,
          cleared_by, actor, recorded_at, holder):
    """Return the record to append, or raise Refused.

    `actions` and `blockers` are the texts the caller named. Exactly one
    of them, total, is a checkpoint. Anything else is two next actions, or
    none.
    """
    actions = [t for t in (actions or []) if t is not None]
    blockers = [t for t in (blockers or []) if t is not None]
    probed = {
        "actions": actions, "blockers": blockers, "url": url, "sha": sha,
        "baseline_revision": baseline_revision,
        "baseline_command": baseline_command,
        "baseline_detail": baseline_detail, "blocker_link": blocker_link,
        "cleared_by": cleared_by, "actor": actor,
    }
    for text in _strings(probed):
        if _SECRET.search(text):
            raise Refused("remove the secret")

    if len(actions) + len(blockers) != 1:
        raise Refused("name one next action or one blocker")
    if not _full_link(url) or not _full_rev(sha) or not _full_rev(baseline_revision):
        raise Refused("give the full link")
    if not (baseline_command or "").strip() or baseline_result not in ("green", "red"):
        raise Refused("a checkpoint needs a baseline revision and its smoke check")

    if blockers:
        if not _full_link(blocker_link):
            raise Refused("link the authoritative record")
        if not (cleared_by or "").strip():
            raise Refused("name who can clear it")
        nxt = {"type": "blocker", "text": blockers[0].strip(),
               "link": blocker_link.strip(), "cleared_by": cleared_by.strip()}
    else:
        if holder and actor != holder:
            raise Refused("claim held by %s" % holder)
        nxt = {"type": "action", "text": actions[0].strip(),
               "link": "", "cleared_by": ""}

    return {
        "recorded_at": recorded_at,
        "recorded_by": actor,
        "baseline": {
            "revision": baseline_revision.strip(),
            "command": baseline_command.strip(),
            "result": baseline_result,
            "detail": (baseline_detail or "").strip(),
            "ran_at": baseline_ran_at or recorded_at,
        },
        "revision": {"url": url.strip(), "sha": sha.strip()},
        "next": nxt,
    }
