#!/usr/bin/env python3
"""Record and verify the prepared OpenWrt source/config/feed state before compilation."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

FORMAT = 2
CONTROL_FILES = (
    ".config",
    ".config.v2-wanted",
    "diffconfig.txt",
    "feeds.conf.default",
    "files/etc/rd03v2-release",
    "files/etc/apk/repositories.d/distfeeds.list",
)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def git_bytes(path, *args):
    return subprocess.check_output(["git", "-C", str(path), *args], stderr=subprocess.STDOUT)


def untracked_files(repo):
    raw = git_bytes(repo, "ls-files", "--others", "--exclude-standard", "-z")
    result = {}
    for item in raw.split(b"\0"):
        if not item:
            continue
        relative = os.fsdecode(item)
        target = repo / relative
        if target.is_symlink():
            value = b"symlink\0" + os.fsencode(os.readlink(target))
        elif target.is_file():
            value = b"file\0" + target.read_bytes()
        else:
            value = b"other\0"
        result[relative] = sha256(value)
    return result


def repository_state(repo):
    head = git_bytes(repo, "rev-parse", "HEAD").decode().strip()
    status = git_bytes(repo, "status", "--porcelain=v1", "--untracked-files=all").decode()
    diff = git_bytes(repo, "diff", "--binary", "HEAD")
    return {
        "head": head,
        "status_sha256": sha256(status.encode()),
        "diff_sha256": sha256(diff),
        "untracked": untracked_files(repo),
    }


def feed_links(tree):
    directory = Path(tree) / "package/feeds"
    result = {}
    if directory.is_dir():
        for path in sorted(directory.rglob("*")):
            if path.is_symlink():
                result[str(path.relative_to(tree))] = os.readlink(path)
    return result


def directory_state(directory):
    directory = Path(directory)
    if directory.is_symlink():
        return {"@root": sha256(b"symlink\0" + os.fsencode(os.readlink(directory)))}
    if directory.is_file():
        return {"@root": sha256(b"file\0" + directory.read_bytes())}
    if not directory.exists():
        return {"@root": sha256(b"missing\0")}
    if not directory.is_dir():
        return {"@root": sha256(b"special\0")}
    result = {}
    for path in sorted(directory.rglob("*")):
        relative = str(path.relative_to(directory))
        if path.is_symlink():
            value = b"symlink\0" + os.fsencode(os.readlink(path))
        elif path.is_file():
            value = b"file\0" + path.read_bytes()
        elif path.is_dir():
            value = b"directory\0"
        else:
            value = b"special\0"
        result[relative] = sha256(value)
    return result


def snapshot(tree, source_repo):
    tree = Path(tree).resolve(strict=True)
    source_repo = Path(source_repo).resolve(strict=True)
    if not (tree / ".git").exists():
        raise ValueError("prepared tree is not a Git worktree")
    if not (source_repo / ".git").exists():
        raise ValueError("project source is not a Git worktree")
    root_state = repository_state(tree)
    project_state = repository_state(source_repo)
    feeds = tree / "feeds"
    feed_states = {}
    if feeds.is_dir():
        for feed in sorted(feeds.iterdir()):
            if feed.is_dir() and (feed / ".git").exists():
                feed_states[feed.name] = repository_state(feed)
    control = {}
    for relative in CONTROL_FILES:
        path = tree / relative
        if path.is_symlink():
            control[relative] = sha256(b"symlink\0" + os.fsencode(os.readlink(path)))
        elif path.is_file():
            control[relative] = sha256(path.read_bytes())
        else:
            control[relative] = None
    return {
        "tree": str(tree),
        "source_repo": str(source_repo),
        "project_repository": project_state,
        "root_repository": root_state,
        "feeds": feed_states,
        "feed_links": feed_links(tree),
        "generated_dirs": {"tmp": directory_state(tree / "tmp")},
        "control_files": control,
    }


def write_manifest(tree, output, source_repo):
    tree = Path(tree).resolve(strict=True)
    source_repo = Path(source_repo).resolve(strict=True)
    output = Path(output).resolve()
    for root in (tree, source_repo):
        try:
            output.relative_to(root)
        except ValueError:
            continue
        raise ValueError("prepared-state manifest must be stored outside both Git worktrees")
    manifest = {"format": FORMAT, "snapshot": snapshot(tree, source_repo)}
    output.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=output.name + ".", dir=str(output.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
            json.dump(manifest, stream, sort_keys=True, indent=2)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(temporary, 0o600)
        os.replace(temporary, output)
    except Exception:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass
        raise
    return manifest


def verify_manifest(tree, manifest_path, source_repo):
    try:
        recorded = json.loads(Path(manifest_path).read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError("cannot read prepared-state manifest: " + str(exc)) from exc
    if (not isinstance(recorded, dict) or set(recorded) != {"format", "snapshot"}
            or type(recorded.get("format")) is not int or recorded["format"] != FORMAT
            or not isinstance(recorded.get("snapshot"), dict)):
        raise ValueError("unsupported or malformed prepared-state manifest")
    current = snapshot(tree, source_repo)
    expected = recorded["snapshot"]
    if current != expected:
        changed = sorted(key for key in set(current) | set(expected)
                         if current.get(key) != expected.get(key))
        raise ValueError("prepared state changed after PREPARE_ONLY: " + ", ".join(changed))
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    create = commands.add_parser("create", help="record prepared state outside both Git worktrees")
    create.add_argument("--tree", required=True, type=Path)
    create.add_argument("--manifest", required=True, type=Path)
    create.add_argument("--source-repo", required=True, type=Path)
    verify = commands.add_parser("verify", help="reject changes since PREPARE_ONLY")
    verify.add_argument("--tree", required=True, type=Path)
    verify.add_argument("--manifest", required=True, type=Path)
    verify.add_argument("--source-repo", required=True, type=Path)
    args = parser.parse_args()
    try:
        if args.command == "create":
            write_manifest(args.tree, args.manifest, args.source_repo)
            print("prepared tree manifest: created " + str(args.manifest))
        else:
            verify_manifest(args.tree, args.manifest, args.source_repo)
            print("prepared tree integrity: PASS")
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        parser.exit(1, "prepared-tree-v2: " + str(exc) + "\n")


if __name__ == "__main__":
    main()
