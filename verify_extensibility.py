
import hashlib
import shutil
import subprocess
import sys
import tempfile

from pathlib import Path


ROOT = Path(__file__).resolve().parent

PLUGIN = Path(
    "backend/forecast_plugins/median_method.py"
)


def hashes(root):

    return {
        p.relative_to(root).as_posix():
            hashlib.sha256(
                p.read_bytes()
            ).hexdigest()

        for directory in (
            "backend",
            "frontend",
            "tests"
        )

        for p in (root / directory).rglob("*")

        if p.is_file()

        and p.suffix in {
            ".py",
            ".js",
            ".html",
            ".css"
        }
    }


def run(root, *args):

    subprocess.run(
        [sys.executable, *args],
        cwd=root,
        check=True
    )


def main():

    with tempfile.TemporaryDirectory() as temp:

        work = Path(temp)

        for directory in (
            "backend",
            "frontend",
            "tests"
        ):

            shutil.copytree(
                ROOT / directory,
                work / directory,
                ignore=shutil.ignore_patterns(
                    "__pycache__",
                    "*.pyc",
                    "*.db",
                    "*.db-*",
                    ".env"
                )
            )

        (work / PLUGIN).unlink()

        before = hashes(work)

        print(
            "1. BASELINE WITHOUT MEDIAN",
            flush=True
        )

        run(
            work,
            "-c",
            "from backend.forecast import STRATEGIES; "
            "assert 'median' not in STRATEGIES; "
            "print(list(STRATEGIES))"
        )

        for pattern in (
            "test_hela.py",
            "test_stage3.py"
        ):

            run(
                work,
                "-m",
                "unittest",
                "discover",
                "-s",
                "tests",
                "-p",
                pattern
            )

        print(
            "2. ADD ONLY median_method.py",
            flush=True
        )

        shutil.copy2(
            ROOT / PLUGIN,
            work / PLUGIN
        )

        after = hashes(work)

        changed = [
            name
            for name, digest in before.items()
            if after.get(name) != digest
        ]

        added = sorted(
            set(after) - set(before)
        )

        if changed or added != [PLUGIN.as_posix()]:

            raise RuntimeError(
                f"Unexpected changes: {changed}; "
                f"added: {added}"
            )

        print(
            f"Unchanged existing source files: {len(before)}",
            flush=True
        )

        print(
            f"Added: {added}",
            flush=True
        )

        print(
            "3. REGRESSION AND NEW FEATURE TESTS",
            flush=True
        )

        run(
            work,
            "-m",
            "unittest",
            "discover",
            "-s",
            "tests",
            "-v"
        )

        print(
            "PASS: one added file; "
            "existing files unchanged; tests passed",
            flush=True
        )


if __name__ == "__main__":
    main()
