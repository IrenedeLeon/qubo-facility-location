#!/usr/bin/env python3
"""Run static analysis, tests, and coverage checks."""

import os
import subprocess
import sys


# =============================
# Configuration
# =============================
ENV_NAME = "qubo-facility-location"
PYLINT_MIN_SCORE = 6.5
COVERAGE_MIN = 90
STEPS = 4

SOURCE_PATHS = (
    "src/",
    "api/",
    "contracts/",
    "frontend/",
    "executables/",
    "tests/",
    "scripts/",
)


# =============================
# Conda
# =============================
def find_conda() -> str:
    """Locate a working Conda executable.

    Preference order:
        1. CONDA_EXE environment variable.
        2. 'conda' available on PATH.

    Returns:
        Path or command corresponding to a working Conda executable.

    Raises:
        RuntimeError: If no working Conda executable can be found.
    """
    candidates = []

    conda_exe = os.environ.get("CONDA_EXE")

    if conda_exe:
        candidates.append(conda_exe)

    candidates.append("conda")

    checked = set()

    for candidate in candidates:
        if candidate in checked:
            continue

        checked.add(candidate)

        try:
            subprocess.run(
                [candidate, "--version"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=True,
            )
            return candidate

        except (OSError, subprocess.CalledProcessError):
            continue

    raise RuntimeError(
        "Could not locate a working Conda executable. "
        "Please make sure Conda is installed and accessible."
    )


def env_exists(conda_exe: str) -> bool:
    """Check whether the configured Conda environment exists."""
    try:
        process = subprocess.run(
            [conda_exe, "env", "list"],
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError as error:
        err(f"Could not inspect Conda environments: {error}")
        return False

    if process.returncode != 0:
        err("Could not retrieve Conda environments.")
        return False

    for line in process.stdout.splitlines():
        line = line.strip()

        if not line or line.startswith("#"):
            continue

        name = line.split()[0]

        if name == ENV_NAME:
            return True

    return False


# =============================
# Command-line interface
# =============================
SEP = "-" * 60
BIGSEP = "=" * 60


def supports_ansi() -> bool:
    """Return whether ANSI formatting is supported."""
    return sys.stdout.isatty()


if supports_ansi():
    GREEN = "\033[92m"
    RED = "\033[91m"
    YELLOW = "\033[93m"
    BLUE = "\033[94m"
    RESET = "\033[0m"
else:
    GREEN = RED = YELLOW = BLUE = RESET = ""


def info(msg: str) -> None:
    """Print an informational message."""
    print(f"{BLUE}{msg}{RESET}")


def ok(msg: str) -> None:
    """Print a successful check message."""
    print(f"{GREEN}OK:{RESET} {msg}")


def warn(msg: str) -> None:
    """Print a warning message."""
    print(f"{YELLOW}WARNING:{RESET} {msg}")


def err(msg: str) -> None:
    """Print an error message."""
    print(f"{RED}ERROR:{RESET} {msg}")


def step(title: str, idx: int) -> None:
    """Print the header for a pipeline step."""
    print()
    info(SEP)
    info(f"[{idx}/{STEPS}] {title}")
    info(SEP)


# =============================
# Command execution
# =============================
def run(cmd: list[str]) -> int:
    """Execute a command and return its exit code."""
    info(f"$ {' '.join(cmd)}")

    try:
        process = subprocess.run(
            cmd,
            check=False,
        )
    except OSError as error:
        err(f"Could not execute command: {error}")
        return 1

    return process.returncode


def conda_run(
    conda_exe: str,
    args: list[str],
) -> int:
    """Execute a command inside the configured Conda environment."""
    return run(
        [
            conda_exe,
            "run",
            "-n",
            ENV_NAME,
            *args,
        ]
    )


# =============================
# Quality checks
# =============================
def run_check(
    conda_exe: str,
    title: str,
    idx: int,
    args: list[str],
) -> bool:
    """Execute a quality check and report its outcome."""
    step(title, idx)

    return_code = conda_run(conda_exe, args)

    if return_code != 0:
        err(f"Check failed (exit code: {return_code})")
        return False

    ok("Check passed")
    return True


def run_quality_checks(conda_exe: str) -> bool:
    """Run static analysis, tests, and coverage checks."""

    # [1/4] Pylint
    pylint_passed = run_check(
        conda_exe=conda_exe,
        title=f"Running pylint (min={PYLINT_MIN_SCORE})...",
        idx=1,
        args=[
            "pylint",
            *SOURCE_PATHS,
            f"--fail-under={PYLINT_MIN_SCORE}",
        ],
    )

    # [2/4] Mypy
    mypy_passed = run_check(
        conda_exe=conda_exe,
        title="Running mypy...",
        idx=2,
        args=[
            "mypy",
            *SOURCE_PATHS,
            "--install-types",
            "--non-interactive",
            "--ignore-missing-imports",
        ],
    )

    # [3/4] Tests
    tests_passed = run_check(
        conda_exe=conda_exe,
        title="Running tests...",
        idx=3,
        args=[
            "coverage",
            "run",
            "--branch",
            "--source=src,api,contracts,frontend",
            "-m",
            "unittest",
            "discover",
            "-s",
            "tests",
        ],
    )

    # [4/4] Coverage
    coverage_passed = False

    if tests_passed:
        coverage_passed = run_check(
            conda_exe=conda_exe,
            title=f"Coverage report (min={COVERAGE_MIN}%)...",
            idx=4,
            args=[
                "coverage",
                "report",
                "-m",
                "--precision=2",
                f"--fail-under={COVERAGE_MIN}",
            ],
        )
    else:
        step("Coverage report", 4)
        warn("Coverage check skipped because tests failed.")

    return all(
        (
            pylint_passed,
            mypy_passed,
            tests_passed,
            coverage_passed,
        )
    )


# =============================
# Pipeline entry point
# =============================
def main() -> int:
    """Run the repository quality checks."""
    info(BIGSEP)
    info(f"  Checks pipeline (environment: {ENV_NAME})")
    info(BIGSEP)

    # Check Conda
    print()
    info(SEP)
    info("Checking Conda...")
    info(SEP)

    try:
        conda_exe = find_conda()
    except RuntimeError as error:
        err(str(error))
        return 1

    ok(f"Using Conda executable: {conda_exe}")

    # Check environment
    print()
    info(SEP)
    info(f'Checking environment "{ENV_NAME}"...')
    info(SEP)

    if not env_exists(conda_exe):
        err(f'Could not verify Conda environment "{ENV_NAME}".')
        warn("If the environment is missing, run:")
        print()
        print("  conda env create -f environment.yml")
        print(f"  conda activate {ENV_NAME}")
        print()
        return 1

    ok(f"Environment {ENV_NAME} found")

    # Execute quality checks
    checks_passed = run_quality_checks(conda_exe)

    # Final summary
    print()
    info(BIGSEP)

    if checks_passed:
        ok(f"Checks finished. Project {ENV_NAME} ready")
        info(BIGSEP)
        return 0

    warn("There were failures in the quality checks.")
    info(BIGSEP)

    return 1


if __name__ == "__main__":
    raise SystemExit(main())