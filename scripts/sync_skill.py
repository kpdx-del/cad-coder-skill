"""Check an installation against published main. Only --update writes to it."""
import argparse
import os
from pathlib import Path
import stat
import subprocess
import sys

REMOTE = "https://github.com/kpdx-del/chimo-cad.git"
LEGACY_REMOTE = "https://github.com/kpdx-del/cad-coder-skill.git"
BRANCH = "main"


def git(folder, *args):
    return subprocess.run(
        ["git", "--no-optional-locks", *args], cwd=folder, check=True, text=True,
        stdout=subprocess.PIPE, env={**os.environ, "GIT_TERMINAL_PROMPT": "0"},
        timeout=120,
    ).stdout.strip()


def clean_head(target):
    if git(target, "remote", "get-url", "origin") not in (REMOTE, LEGACY_REMOTE):
        raise ValueError("Unexpected origin, refusing to sync")
    if git(target, "branch", "--show-current") != BRANCH:
        raise ValueError("Local checkout is not on published main")
    changes = git(target, "status", "--porcelain", "--untracked-files=all")
    if changes:
        raise ValueError(f"Local changes found, refusing to sync:\n{changes}")
    return git(target, "rev-parse", "HEAD")


def migrate_origin(target):
    if git(target, "remote", "get-url", "origin") == LEGACY_REMOTE:
        git(target, "remote", "set-url", "origin", REMOTE)


def sync(target, *, update=False):
    ref = f"refs/heads/{BRANCH}"
    published = git(None, "ls-remote", "--exit-code", REMOTE, ref).split()[0]
    print(f"Published {BRANCH}: {published}", flush=True)
    if not os.path.lexists(target):
        if not update:
            print(f"Not installed: {target}")
            return 1
        target.parent.mkdir(parents=True, exist_ok=True)
        git(None, "clone", "--single-branch", "--branch", BRANCH, REMOTE, str(target))
    elif (target.is_symlink() or
          getattr(target.lstat(), "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT or
          not (target / ".git").is_dir()):
        raise ValueError(f"Unmanaged installation or link: {target}. Preserve and compare it before migrating.")
    local = clean_head(target)
    print(f"Installed: {local}")
    if local == published:
        if update:
            migrate_origin(target)
        return 0
    if not update:
        return 1
    # Never fetch via the former name, which could be reassigned.
    git(target, "fetch", "--no-tags", REMOTE, f"{ref}:refs/remotes/origin/{BRANCH}")
    if git(target, "rev-parse", "FETCH_HEAD") != published:
        raise ValueError("Remote changed during check, rerun before updating")
    if git(target, "merge-base", local, published) != local:
        raise ValueError("Local commits found, refusing to sync")
    if clean_head(target) != local:
        raise ValueError("Local revision changed during update")
    git(target, "merge", "--ff-only", "--no-overwrite-ignore", published)
    if git(target, "rev-parse", "HEAD") != published:
        raise ValueError("Update did not reach the checked revision")
    migrate_origin(target)
    print(f"Updated: {published}")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--check", action="store_true", help="read-only check (default)")
    group.add_argument("--update", action="store_true", help="install or fast-forward clean main")
    args = parser.parse_args()
    home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    try:
        return sync(home / "skills" / "cad-coder", update=args.update)
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        print(f"Sync stopped: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
