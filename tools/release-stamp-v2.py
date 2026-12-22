#!/usr/bin/env python3
"""Create and read the non-executable JSON release stamp embedded in RD03v2 images."""
import argparse
import json
import os
from pathlib import Path
import re
import tempfile
from urllib.parse import urlsplit

FIELDS = {"format", "tag", "base", "feeds_lock_sha256", "repository_url"}
TAG_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}\Z")
HOST_RE = re.compile(
    r"(?=.{1,253}\Z)(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)"
    r"(?:\.(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?))*\Z"
)
PATH_RE = re.compile(r"/(?:[A-Za-z0-9._-]+/)*packages\.adb\Z")


def validate_tag(value):
    if not isinstance(value, str) or not TAG_RE.fullmatch(value):
        raise ValueError("tag must contain only 1-128 ASCII letters, digits, dot, underscore or hyphen")
    return value


def validate_repository_url(value, allow_http=False):
    if not isinstance(value, str) or not value or len(value) > 2048:
        raise ValueError("repository URL must be a non-empty string of at most 2048 characters")
    # urllib.parse.urlsplit() silently strips ASCII tabs/newlines (and CR) before
    # parsing. Reject them in the original value first: the unmodified URL is also
    # written verbatim to distfeeds.list, where those characters would split lines.
    if any(ord(ch) < 0x20 or ord(ch) == 0x7f for ch in value):
        raise ValueError("repository URL must not contain ASCII control characters")
    if any(ch.isspace() for ch in value):
        raise ValueError("repository URL must not contain whitespace")
    try:
        parsed = urlsplit(value)
    except ValueError as exc:
        raise ValueError("invalid repository URL") from exc
    allowed_schemes = ("https", "http") if allow_http else ("https",)
    if parsed.scheme not in allowed_schemes:
        raise ValueError("repository URL must use HTTPS")
    if not parsed.hostname or not HOST_RE.fullmatch(parsed.hostname):
        raise ValueError("repository URL must use a valid ASCII DNS hostname")
    if parsed.netloc != parsed.hostname:
        raise ValueError("repository URL must not contain credentials, a port or non-canonical host syntax")
    if parsed.query or parsed.fragment:
        raise ValueError("repository URL must not contain a query or fragment")
    if not PATH_RE.fullmatch(parsed.path):
        raise ValueError("repository URL path must end in /packages.adb and contain only safe path segments")
    if any(segment in {".", ".."} for segment in parsed.path.split("/")):
        raise ValueError("repository URL path must not contain dot segments")
    return value


def validate_stamp(stamp, allow_http=False):
    if not isinstance(stamp, dict) or set(stamp) != FIELDS:
        raise ValueError("release stamp must contain exactly the documented fields")
    if type(stamp.get("format")) is not int or stamp.get("format") != 1:
        raise ValueError("unsupported release stamp format")
    validate_tag(stamp.get("tag"))
    validate_repository_url(stamp.get("repository_url"), allow_http=allow_http)
    base = stamp.get("base")
    if not isinstance(base, str) or not base or len(base) > 512 or any(ord(ch) < 32 for ch in base):
        raise ValueError("invalid release base metadata")
    lock_hash = stamp.get("feeds_lock_sha256")
    if not isinstance(lock_hash, str) or not re.fullmatch(r"[0-9a-f]{16}", lock_hash):
        raise ValueError("feeds_lock_sha256 must be 16 lowercase hexadecimal characters")
    return stamp


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON field: " + key)
        result[key] = value
    return result


def _read_legacy_stamp(raw):
    mapping = {
        "RD03V2_TAG": "tag",
        "RD03V2_BASE": "base",
        "RD03V2_FEEDS_LOCK": "feeds_lock_sha256",
        "RD03V2_REPO": "repository_url",
    }
    values = {}
    for line in raw.splitlines():
        match = re.fullmatch(r"(RD03V2_[A-Z_]+)='([^']*)'", line)
        if not match or match.group(1) not in mapping or mapping[match.group(1)] in values:
            raise ValueError("invalid legacy release stamp")
        values[mapping[match.group(1)]] = match.group(2)
    if set(values) != set(mapping.values()):
        raise ValueError("incomplete legacy release stamp")
    # The former writer allowed HTTP URLs. Keep that narrow legacy compatibility,
    # while all new JSON stamps and writes remain HTTPS-only.
    return validate_stamp({"format": 1, **values}, allow_http=True)


def read_stamp(path):
    try:
        raw = Path(path).read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        raise ValueError("cannot read release stamp: " + str(exc)) from exc
    try:
        stamp = json.loads(raw, object_pairs_hook=_unique_object)
    except json.JSONDecodeError:
        # Existing v2 images used a fixed four-line shell assignment file. Parse that
        # exact grammar as plain text; never source it or evaluate any part of it.
        return _read_legacy_stamp(raw)
    return validate_stamp(stamp)


def write_stamp(path, tag, base, feeds_lock_sha256, repository_url):
    stamp = validate_stamp({
        "format": 1,
        "tag": tag,
        "base": base,
        "feeds_lock_sha256": feeds_lock_sha256,
        "repository_url": repository_url,
    })
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=destination.name + ".", dir=str(destination.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
            json.dump(stamp, stream, ensure_ascii=True, sort_keys=True, indent=2)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(temporary, 0o644)
        os.replace(temporary, destination)
    except Exception:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass
        raise
    return stamp


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    writer = commands.add_parser("write", help="write a validated JSON release stamp")
    writer.add_argument("--file", required=True, type=Path)
    writer.add_argument("--tag", required=True)
    writer.add_argument("--base", required=True)
    writer.add_argument("--feeds-lock-sha256", required=True)
    writer.add_argument("--repository-url", required=True)
    reader = commands.add_parser("get", help="validate a stamp and print one field")
    reader.add_argument("--file", required=True, type=Path)
    reader.add_argument("--field", required=True, choices=("tag", "base", "feeds_lock_sha256", "repository_url"))
    validator = commands.add_parser("validate", help="validate the complete stamp")
    validator.add_argument("--file", required=True, type=Path)
    args = parser.parse_args()
    try:
        if args.command == "write":
            write_stamp(args.file, args.tag, args.base, args.feeds_lock_sha256, args.repository_url)
        else:
            stamp = read_stamp(args.file)
            if args.command == "get":
                print(stamp[args.field])
            else:
                print("release stamp: valid JSON format 1")
    except (ValueError, OSError) as exc:
        parser.exit(1, "release-stamp-v2: " + str(exc) + "\n")


if __name__ == "__main__":
    main()
