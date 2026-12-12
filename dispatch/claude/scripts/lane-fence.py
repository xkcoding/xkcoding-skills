#!/usr/bin/env python3
"""lane-fence.py - PreToolUse hook of a claude lane: Claude Code's file-writing tools may write only inside the
lane's worktree.

Claude Code's sandbox covers shell commands only; its Edit / Write / MultiEdit / NotebookEdit tools run outside it.
The lane's session-only settings (written by lane.py) register this script for those tools:

  python3 lane-fence.py <worktree> block|ask

It reads the hook input (JSON) on stdin, resolves the target the way the filesystem will (relative paths against
the hook's cwd, symbolic links followed) and stays silent when the target lies inside the worktree. Otherwise it
answers with permissionDecision "deny" (block: the reason goes back to the model) or "ask" (a human decides).
Input it cannot read is refused: the fence fails closed.

Standard library only; Python 3.9+.
"""

import json
import os
import sys


def decide(decision, reason):
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": decision,
                                             "permissionDecisionReason": reason}}))
    sys.exit(0)


def main():
    if len(sys.argv) != 3 or sys.argv[2] not in ("block", "ask"):
        decide("deny", "dispatch lane fence: called without a worktree and a posture; refusing every write")
    root = os.path.realpath(sys.argv[1])
    outside = "deny" if sys.argv[2] == "block" else "ask"
    try:
        data = json.load(sys.stdin)
        tool_input = data.get("tool_input") or {}
        target = tool_input.get("file_path") or tool_input.get("notebook_path")
        if not isinstance(target, str) or not target:
            raise ValueError("no file path in the tool input")
        base = data.get("cwd") if isinstance(data.get("cwd"), str) and data.get("cwd") else root
        resolved = os.path.realpath(os.path.join(base, os.path.expanduser(target)))
    except Exception as exc:  # anything unreadable is refused, never waved through
        decide("deny", "dispatch lane fence: cannot read the hook input ({}); refusing the write".format(exc))
    if resolved == root or resolved.startswith(root + os.sep):
        sys.exit(0)
    decide(outside, "dispatch lane: file tools may only write inside the lane's worktree {}; {} resolves to {}"
           .format(root, target, resolved))


if __name__ == "__main__":
    main()
