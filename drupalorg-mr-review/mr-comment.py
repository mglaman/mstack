#!/usr/bin/env python3
"""
Post review comments to a Drupal.org GitLab MR via glab api.

Usage:
  mr-comment.py [-R project/<name>] <subcommand> ...

Live comments (visible to everyone right away):
  inline <mr-iid> <base_sha> <start_sha> <head_sha> <new_path> <new_line> <body>
  note <mr-iid> <body>
  reply <mr-iid> <discussion_id> <body>
  find-discussion <mr-iid> <note_id>
  delete <mr-iid> <note_id>
  list <mr-iid> [limit]

Draft comments (pending until the author clicks "Submit review"):
  draft-inline <mr-iid> <new_path> <new_line> <body>
  draft-note <mr-iid> <body>
  draft-edit <mr-iid> <draft_id> <body>
  draft-list <mr-iid>
  draft-delete <mr-iid> <draft_id>
  draft-publish <mr-iid>

Without -R, run from a git checkout of the project so glab resolves :id.
With -R (e.g. -R project/drupal), run from anywhere.
Body text is the last argument, or stdin when the argument is '-'.

draft-inline and inline find the line in the MR diff. They set old_line for
unchanged lines inside a hunk, and refuse lines outside every hunk, which
GitLab cannot anchor.
"""

import json
import os
import subprocess
import sys
import tempfile
from urllib.parse import quote

DRUPALCODE_HOSTNAME = "git.drupalcode.org"
PAGE_SIZE = 100

project_ref = ":id"
hostname_args = []


def glab_api(endpoint, method="GET", payload=None):
    command = ["glab", "api", endpoint, *hostname_args]
    if method != "GET":
        command += ["--method", method]
    payload_path = None
    if payload is not None:
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as payload_file:
            json.dump(payload, payload_file)
            payload_path = payload_file.name
        command += ["--input", payload_path, "-H", "Content-Type: application/json"]
    try:
        result = subprocess.run(command, capture_output=True, text=True)
    finally:
        if payload_path:
            os.unlink(payload_path)

    if result.returncode != 0:
        print(f"Error: {result.stderr.strip() or result.stdout.strip()}", file=sys.stderr)
        sys.exit(1)

    return json.loads(result.stdout) if result.stdout.strip() else None


def glab_api_pages(endpoint):
    """Yield every item from a paginated list endpoint."""
    page = 1
    while True:
        items = glab_api(f"{endpoint}?per_page={PAGE_SIZE}&page={page}")
        yield from items
        if len(items) < PAGE_SIZE:
            return
        page += 1


def mr_endpoint(mr_iid, path=""):
    return f"projects/{project_ref}/merge_requests/{mr_iid}{path}"


def read_body(arg):
    if arg == "-":
        return sys.stdin.read().strip()
    return arg


def fetch_diff_refs(mr_iid):
    return glab_api(mr_endpoint(mr_iid))["diff_refs"]


def fetch_file_diff(mr_iid, new_path):
    for file_diff in glab_api_pages(mr_endpoint(mr_iid, "/diffs")):
        if file_diff["new_path"] == new_path:
            return file_diff
    print(f"Error: {new_path} is not changed in MR !{mr_iid}.", file=sys.stderr)
    sys.exit(1)


def map_new_lines(diff_text):
    """Map each new-file line shown in the diff to its old line, or None if added."""
    old_line_by_new_line = {}
    old_line = new_line = 0
    for diff_line in diff_text.splitlines():
        if diff_line.startswith("@@"):
            old_start, new_start = diff_line.split(" ")[1:3]
            old_line = int(old_start[1:].split(",")[0])
            new_line = int(new_start[1:].split(",")[0])
        elif diff_line.startswith("+"):
            old_line_by_new_line[new_line] = None
            new_line += 1
        elif diff_line.startswith("-"):
            old_line += 1
        elif diff_line.startswith("\\"):
            continue
        else:
            old_line_by_new_line[new_line] = old_line
            old_line += 1
            new_line += 1
    return old_line_by_new_line


def build_position(mr_iid, new_path, new_line, diff_refs=None):
    new_line = int(new_line)
    file_diff = fetch_file_diff(mr_iid, new_path)
    old_line_by_new_line = map_new_lines(file_diff["diff"])
    if new_line not in old_line_by_new_line:
        shown_lines = sorted(old_line_by_new_line)
        print(
            f"Error: {new_path}:{new_line} is outside the diff hunks, so GitLab can't anchor it. "
            f"Lines shown in the diff: {format_line_ranges(shown_lines)}.",
            file=sys.stderr,
        )
        sys.exit(1)

    diff_refs = diff_refs or fetch_diff_refs(mr_iid)
    position = {
        "position_type": "text",
        "base_sha": diff_refs["base_sha"],
        "start_sha": diff_refs["start_sha"],
        "head_sha": diff_refs["head_sha"],
        "old_path": file_diff["old_path"],
        "new_path": new_path,
        "new_line": new_line,
    }
    old_line = old_line_by_new_line[new_line]
    if old_line is not None:
        position["old_line"] = old_line
    return position


def format_line_ranges(lines):
    ranges = []
    for line in lines:
        if ranges and line == ranges[-1][1] + 1:
            ranges[-1][1] = line
        else:
            ranges.append([line, line])
    return ", ".join(str(start) if start == end else f"{start}-{end}" for start, end in ranges)


def cmd_inline(mr_iid, base_sha, start_sha, head_sha, new_path, new_line, body):
    diff_refs = {"base_sha": base_sha, "start_sha": start_sha, "head_sha": head_sha}
    position = build_position(mr_iid, new_path, new_line, diff_refs)
    data = glab_api(mr_endpoint(mr_iid, "/discussions"), method="POST", payload={"body": body, "position": position})
    note = data["notes"][0]
    if data.get("individual_note"):
        print(f"WARNING: posted as general note (position may be wrong) — note_id={note['id']}", file=sys.stderr)
    else:
        print(f"OK DiffNote note_id={note['id']} line={new_line} file={new_path}")


def cmd_note(mr_iid, body):
    data = glab_api(mr_endpoint(mr_iid, "/notes"), method="POST", payload={"body": body})
    print(f"OK note_id={data['id']}")


def cmd_reply(mr_iid, discussion_id, body):
    data = glab_api(mr_endpoint(mr_iid, f"/discussions/{discussion_id}/notes"), method="POST", payload={"body": body})
    print(f"OK reply note_id={data['id']}")


def cmd_find_discussion(mr_iid, note_id):
    note_id = int(note_id)
    for discussion in glab_api_pages(mr_endpoint(mr_iid, "/discussions")):
        for note in discussion.get("notes", []):
            if note["id"] == note_id:
                print(discussion["id"])
                return
    print(f"Note {note_id} not found", file=sys.stderr)
    sys.exit(1)


def cmd_delete(mr_iid, note_id):
    glab_api(mr_endpoint(mr_iid, f"/notes/{note_id}"), method="DELETE")
    print(f"OK deleted note_id={note_id}")


def cmd_list(mr_iid, limit=10):
    for note in glab_api(mr_endpoint(mr_iid, f"/notes?per_page={limit}&sort=desc")):
        author = note.get("author", {}).get("username", "?")
        note_type = note.get("type") or "Note"
        print(f"  [{note_type}] id={note['id']} author={author} body={note['body'][:70]!r}")


def create_draft(mr_iid, body, position=None):
    payload = {"note": body}
    if position:
        payload["position"] = position
    draft = glab_api(mr_endpoint(mr_iid, "/draft_notes"), method="POST", payload=payload)
    if position and not draft.get("line_code"):
        glab_api(mr_endpoint(mr_iid, f"/draft_notes/{draft['id']}"), method="DELETE")
        print(f"Error: GitLab did not anchor the draft to {position['new_path']}:{position['new_line']}; deleted it.", file=sys.stderr)
        sys.exit(1)
    return draft


def describe_draft(draft):
    position = draft.get("position") or {}
    if draft.get("line_code"):
        return f"draft_id={draft['id']} file={position.get('new_path')} line={position.get('new_line')}"
    return f"draft_id={draft['id']} general"


def cmd_draft_inline(mr_iid, new_path, new_line, body):
    draft = create_draft(mr_iid, body, build_position(mr_iid, new_path, new_line))
    print(f"OK {describe_draft(draft)}")


def cmd_draft_note(mr_iid, body):
    draft = create_draft(mr_iid, body)
    print(f"OK {describe_draft(draft)}")


def fetch_draft(mr_iid, draft_id):
    for draft in glab_api_pages(mr_endpoint(mr_iid, "/draft_notes")):
        if draft["id"] == int(draft_id):
            return draft
    print(f"Draft {draft_id} not found", file=sys.stderr)
    sys.exit(1)


def cmd_draft_edit(mr_iid, draft_id, body):
    """Inline drafts are deleted and posted again: a PUT with only the note wipes the position."""
    draft = fetch_draft(mr_iid, draft_id)
    if not draft.get("line_code"):
        glab_api(mr_endpoint(mr_iid, f"/draft_notes/{draft_id}"), method="PUT", payload={"note": body})
        print(f"OK draft_id={draft_id} general")
        return
    old_position = draft["position"]
    new_position = build_position(mr_iid, old_position["new_path"], old_position["new_line"])
    replacement = create_draft(mr_iid, body, new_position)
    glab_api(mr_endpoint(mr_iid, f"/draft_notes/{draft_id}"), method="DELETE")
    print(f"OK replaced draft_id={draft_id} with {describe_draft(replacement)}")


def cmd_draft_list(mr_iid):
    drafts = list(glab_api_pages(mr_endpoint(mr_iid, "/draft_notes")))
    if not drafts:
        print("No pending drafts.")
    for draft in drafts:
        print(f"  {describe_draft(draft)} body={draft['note'][:70]!r}")


def cmd_draft_delete(mr_iid, draft_id):
    glab_api(mr_endpoint(mr_iid, f"/draft_notes/{draft_id}"), method="DELETE")
    print(f"OK deleted draft_id={draft_id}")


def cmd_draft_publish(mr_iid):
    glab_api(mr_endpoint(mr_iid, "/draft_notes/bulk_publish"), method="POST")
    print("OK published all pending drafts")


SUBCOMMANDS = {
    "inline": (cmd_inline, ["mr-iid", "base_sha", "start_sha", "head_sha", "new_path", "new_line", "body"]),
    "note": (cmd_note, ["mr-iid", "body"]),
    "reply": (cmd_reply, ["mr-iid", "discussion_id", "body"]),
    "find-discussion": (cmd_find_discussion, ["mr-iid", "note_id"]),
    "delete": (cmd_delete, ["mr-iid", "note_id"]),
    "list": (cmd_list, ["mr-iid"]),
    "draft-inline": (cmd_draft_inline, ["mr-iid", "new_path", "new_line", "body"]),
    "draft-note": (cmd_draft_note, ["mr-iid", "body"]),
    "draft-edit": (cmd_draft_edit, ["mr-iid", "draft_id", "body"]),
    "draft-list": (cmd_draft_list, ["mr-iid"]),
    "draft-delete": (cmd_draft_delete, ["mr-iid", "draft_id"]),
    "draft-publish": (cmd_draft_publish, ["mr-iid"]),
}


def main():
    global project_ref, hostname_args
    args = sys.argv[1:]
    if len(args) >= 2 and args[0] == "-R":
        project_ref = quote(args[1], safe="")
        hostname_args = ["--hostname", DRUPALCODE_HOSTNAME]
        args = args[2:]
    if not args:
        print(__doc__)
        sys.exit(0)

    subcommand, arguments = args[0], args[1:]
    if subcommand not in SUBCOMMANDS:
        print(f"Unknown subcommand: {subcommand}")
        print(__doc__)
        sys.exit(1)

    handler, parameter_names = SUBCOMMANDS[subcommand]
    if len(arguments) < len(parameter_names):
        print(f"Usage: mr-comment.py {subcommand} " + " ".join(f"<{name}>" for name in parameter_names))
        sys.exit(1)
    if subcommand == "list":
        limit = int(arguments[1]) if len(arguments) > 1 else 10
        cmd_list(arguments[0], limit)
        return
    arguments = arguments[:len(parameter_names)]
    if parameter_names[-1] == "body":
        arguments[-1] = read_body(arguments[-1])
    handler(*arguments)


if __name__ == "__main__":
    main()
