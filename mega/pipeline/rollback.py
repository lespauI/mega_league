"""Recover files changed by an interrupted import or publication."""

import os
import shutil
import tempfile
from contextlib import contextmanager
from pathlib import Path


@contextmanager
def file_rollback(root: Path):
    # Keep recovery files outside staging, whose cleanup runs even on failure.
    recovery = Path(tempfile.mkdtemp(prefix=".mega-rollback-", dir=root))
    originals = {}

    def backup(target: Path):
        saved = None
        if target.exists():
            saved = recovery / target.relative_to(root)
            saved.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(target, saved)
        originals[target] = saved

    try:
        yield backup
    except BaseException:
        failed = []
        for target, saved in reversed(originals.items()):
            try:
                if saved is None:
                    target.unlink(missing_ok=True)
                else:
                    os.replace(saved, target)
            except OSError as error:
                failed.append(f"{target}: {error}")
        if failed:
            raise OSError(f"Rollback incomplete. Recovery directory: {recovery}. " + "; ".join(failed))
        shutil.rmtree(recovery, ignore_errors=True)
        raise
    else:
        shutil.rmtree(recovery, ignore_errors=True)
