# SPDX-License-Identifier: GPL-3.0-or-later
"""Generate the repository's testing evidence page from source definitions."""

import argparse
import ast
import difflib
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAGE = "docs/testing.md"
REGENERATE = "python scripts/docs/testing_evidence.py"

COMMENTS = r"//[^\n]*|/\*[\s\S]*?\*/"
QUOTED = r'"(?:\\[\s\S]|[^"\\])*"' r"|'(?:\\[\s\S]|[^'\\])*'"
CPP_TOKENS = re.compile(
    rf"""{COMMENTS}|R"(?P<delimiter>[^ ()\\\n]*)\([\s\S]*?\)(?P=delimiter)"|{QUOTED}"""
)
JS_TOKENS = re.compile(
    rf"""{COMMENTS}|(?P<literal>{QUOTED}|\x60(?:\\[\s\S]|[^\x60\\])*\x60)
    |(?<=[(=,:!?;\[])[ \t]*/(?![*/])(?:\\.|[^/\\\n\[]|\[(?:\\.|[^\]\\\n])*\])+/[a-z]*""",
    re.VERBOSE,
)
GTEST = re.compile(
    r"^\s*TEST(?:_[FP])?\s*\(\s*(\w+)\s*,\s*(\w+)\s*\)\s*\{", re.MULTILINE
)
WEB_TEST = re.compile(
    r"(?<![\w$.])(?P<name>it|test)(?P<modifier>\.(?:skip|only|todo|fixme|fails|concurrent|each))*"
    r"\s*\("
)
AXE_BUILDER = r"\bnew\s+AxeBuilder\s*\("
JS_FUNCTION = re.compile(r"\bfunction\s+(\w+)\([^)]*\)\s*(?::\s*[\w<>]+\s*)?\{")
UNIT_FILE = re.compile(r"\.(?:test|spec)\.[cm]?[jt]sx?$")
VITEST_EXCLUDED_DIRS = {
    "node_modules",
    "dist",
    "cypress",
    ".idea",
    ".git",
    ".cache",
    ".output",
    ".temp",
}


def count_python(path: Path) -> int:
    """Count module-level tests and methods on pytest or unittest test classes."""
    module = ast.parse(read(path), filename=str(path))
    bases = {"unittest.TestCase", "TestCase"}
    for node in module.body:
        if isinstance(node, ast.Import):
            bases.update(
                f"{item.asname or item.name}.TestCase"
                for item in node.names
                if item.name == "unittest"
            )
        if isinstance(node, ast.ImportFrom) and node.module == "unittest":
            bases.update(
                item.asname or item.name
                for item in node.names
                if item.name == "TestCase"
            )

    def test_functions(body: list[ast.stmt]) -> int:
        return sum(
            isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
            and node.name.startswith("test_")
            for node in body
        )

    return test_functions(module.body) + sum(
        test_functions(node.body)
        for node in module.body
        if isinstance(node, ast.ClassDef)
        and (
            node.name.startswith("Test")
            or any(ast.unparse(base) in bases for base in node.bases)
        )
    )


def count_gtest(path: Path) -> tuple[int, int]:
    """Return all GoogleTest definitions and the CPU/CUDA comparison subset."""
    source = CPP_TOKENS.sub(lambda match: " " + "\n" * match[0].count("\n"), read(path))
    definitions = GTEST.findall(source)
    comparisons = sum(
        suite == "Cuda" and name.startswith(("MatchesCpuOn", "Scenario"))
        for suite, name in definitions
    )
    return len(definitions), comparisons


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def closing_delimiter(source: str, start: int, opening: str, closing: str) -> int:
    depth = 1
    for index in range(start + 1, len(source)):
        char = source[index]
        if char == opening:
            depth += 1
        elif char == closing:
            depth -= 1
            if depth == 0:
                return index
    raise ValueError(f"Unclosed {opening!r} in web test source")


def web_test_bodies(source: str, names: tuple[str, ...]) -> list[str]:
    bodies = []
    for match in WEB_TEST.finditer(source):
        if match["name"] not in names:
            continue
        opening = match.end() - 1
        if match["modifier"] == ".each":
            after_parameters = closing_delimiter(source, opening, "(", ")") + 1
            next_call = re.match(r"\s*\(", source[after_parameters:])
            if not next_call:
                continue
            opening = after_parameters + next_call.end() - 1
        arguments = source[opening + 1 :].lstrip()
        if not re.match(r'""\s*(?:,|\))', arguments):
            continue
        if match["modifier"] in {".fixme", ".skip"} and re.match(r'""\s*\)', arguments):
            continue
        end = closing_delimiter(source, opening, "(", ")")
        bodies.append(source[opening + 1 : end])
    return bodies


def web_source(path: Path) -> str:
    # Keep a marker for a test title while hiding syntax inside strings and comments.
    return JS_TOKENS.sub(lambda match: '""' if match["literal"] else " ", read(path))


def count_vitest(path: Path) -> int:
    return len(web_test_bodies(web_source(path), ("it", "test")))


def count_playwright(path: Path) -> tuple[int, int]:
    """Return Playwright definitions and the subset that calls axe."""
    source = web_source(path)
    axe_calls = [AXE_BUILDER]
    for function in JS_FUNCTION.finditer(source):
        opening = function.end() - 1
        end = closing_delimiter(source, opening, "{", "}")
        if re.search(AXE_BUILDER, source[opening + 1 : end]):
            axe_calls.append(rf"\b{function[1]}\s*\(")
    axe = re.compile("|".join(axe_calls))
    bodies = web_test_bodies(source, ("test",))
    return len(bodies), sum(axe.search(body) is not None for body in bodies)


def count_repository_checks(path: Path) -> int:
    workflow = read(path)
    job = re.search(
        r"^  repo-checks:\n(.*?)(?=^  \w|\Z)", workflow, re.MULTILINE | re.DOTALL
    )
    if not job:
        raise ValueError("Repository checks job is missing from CI")
    names = re.findall(r"^      - name: (.+)$", job[1], re.MULTILINE)
    return sum(not name.startswith("Detect ") for name in names)


def render(root: Path) -> str:
    def python_tests(folder: str) -> int:
        return sum(count_python(path) for path in (root / folder).rglob("test_*.py"))

    sim = root / "sim/tests"
    engine_files = [
        path for path in sim.rglob("*") if path.suffix in {".cc", ".cpp", ".cxx", ".cu"}
    ]
    cpu = gpu = equivalence = 0
    for path in engine_files:
        total, comparisons = count_gtest(path)
        if path.is_relative_to(sim / "gpu"):
            gpu += total
            equivalence += comparisons
        else:
            cpu += total

    web = root / "web"
    vitest = 0
    for directory, subdirectories, files in os.walk(web):
        subdirectories[:] = [
            name for name in subdirectories if name not in VITEST_EXCLUDED_DIRS
        ]
        vitest += sum(
            count_vitest(Path(directory) / name)
            for name in files
            if UNIT_FILE.search(name)
        )
    e2e = accessibility = 0
    for path in (web / "e2e").rglob("*.e2e.ts"):
        total, axe = count_playwright(path)
        e2e += total
        accessibility += axe

    api = python_tests("api/tests")
    deploy = python_tests("deploy")
    scripts = python_tests("scripts")
    repo = count_repository_checks(root / ".github/workflows/ci.yml")
    return f"""<!-- Generated by {REGENERATE}. Run that command from the repository root. -->

# Testing evidence

These are test **definitions** in the source and named verification steps for repository checks.
Parametrization and browser test matrices can expand a definition into several cases. Tests may
skip when a dependency, device, fixture or opt-in setting is missing.

| Kind | Definitions | What it verifies and where it runs |
| --- | ---: | --- |
| Engine unit, CPU (GoogleTest) | {cpu} | Checks spread, input validation, raster I/O, CLI behavior and determinism. Runs in CI job **Engine**. |
| Engine unit, GPU (GoogleTest) | {gpu - equivalence} | Checks CUDA device reporting, determinism, batching, memory and arrival recording. Runs in **GPU tests** on the self-hosted runner. |
| CPU-versus-GPU equivalence (GoogleTest) | {equivalence} | Compares burn probabilities and arrival outputs across seeds and landscapes. Part of the {gpu} GPU GoogleTest definitions in **GPU tests**. |
| API (pytest) | {api} | Checks the HTTP contract, input limits, queue rules, worker behavior and outputs. Runs in **API**. |
| Deployment (`deploy/test_*.py`) | {deploy} | Checks deployment configuration, security headers, container privileges, backup/restore and worker installation. Runs in **Deployment**, which also builds images and checks a real CPU stack, its response headers and its body limit. |
| Launchers and scripts (`scripts/**/test_*.py`) | {scripts} | Checks launcher lifecycle in **API**, data processing in **Engine**, and CI guards and this generator in **Repository checks**. The guard also runs in **GPU tests**. |
| Web unit (Vitest) | {vitest} | Checks UI behavior, translations, API client behavior and raster handling. Runs in **Web**. |
| End-to-end (Playwright) | {e2e} | Checks browser flows in Chromium with a mocked API. Runs in **Web end-to-end** and includes the axe cases below. |
| Accessibility (axe in Playwright) | {accessibility} | Checks accessibility rules in selected keyboard, locale, theme and viewport scenarios in **Web end-to-end**. Each test that invokes axe counts once. |
| Repository checks (CI steps) | {repo} | **Repository checks** enforces SPDX headers, Conventional Commit subjects on PRs and freshness of this page. It tests the GPU event guard and the input gate. |

At the recorded local cross-check, parametrization expanded 133 API definitions to 198 cases,
85 script definitions to 88 cases and 84 Vitest definitions to 125 cases. Deployment matched at
26. Playwright loops expanded 38 definitions to 73 cases, including 7 axe definitions that
expanded to 29 cases. The API job also collects the launcher tests counted under scripts. CTest
also counts process checks, Python test files and CUDA fixtures as entries.
[Collection comparison](../checkpoints/2026-11-30-codex-T-078-testing-evidence.md#tests-and-checks)

## CI pipeline

```text
Pull request or push to main
+-- Repository checks (repo-checks)
    |-- Engine (sim)                 if the sim module is present
    |-- API (api)                    if the api module is present
    |-- Web (web)                    if the web module is present
    |-- Dependency audit (audit)     pip-audit and npm audit
    |-- Web end-to-end (web-e2e)     if the web module is present
    |-- Deployment (deploy)
    +-- GPU tests (gpu)              push to main + sim present + GPU input gate
```

The GPU input gate covers `sim/`, `config/`, `scripts/data/`,
`scripts/ci/gpu_runner_guard*` and manifests under `data/`. It also opens if the base
or diff is unavailable. GPU tests run only on pushes to `main`.
[CI workflow](../.github/workflows/ci.yml)

## Recorded CPU-versus-GPU results

| Run | Recorded result | Source |
| --- | --- | --- |
| RTX 5050 and GTX 1660, flat, wind, slope, mixed fuel and Kresna | 500 members, 400 steps and seeds 11, 22 and 33 per scenario. Maximum absolute probability difference 0 and 0 differing cells in every scenario on both GPUs. | [RTX 5050](model/benchmarks.md#equivalence-cpu-versus-cuda), [GTX 1660](model/benchmarks.md#second-gpu-gtx-1660-sm_75) |
| RTX 5050, CUDA arrival validation | 85 of 85 CTest entries passed, including 17 GPU-labelled entries. All 27 comparisons passed the arrival bound of 0.001 simulation steps on equal-count burned cells. Maximum absolute probability difference 0. | [CUDA hardware validation](model/benchmarks.md#completed-cuda-hardware-validation-10-november-2026) |
| GTX 1660, GPU-labelled CTest suite | 17 of 17 entries passed, with 0 skipped. | [GTX 1660 results](model/benchmarks.md#second-gpu-gtx-1660-sm_75) |
| Submission check on the Kresna tile | 500 members. CPU 5.1 s, GPU 1.9 s. The rasters were byte-identical. | [Submission checkpoint](../checkpoints/2026-11-29-claude-submission-texts.md#done-this-session) |
| T-038 worker failover and takeover | Kresna, 2000 members, 1000 steps, stop 1 s after the claim. 2 December, before the fix: 2 of 4 takeovers finished (52 s), 2 failed on the CPU worker. 3 December, after the fix: 4 of 4 finished on the other GPU worker in 52.4 to 53.1 s, none on the CPU. No claim of ten successful takeovers. | [Failover](benchmarks/failover.md) |
| M-26 restart and power-cut | 3 December: PostgreSQL killed with `kill -9` during a 2000x1000 run, recovered within 1 s and the run finished; GPU worker SIGKILL, restarted by systemd; real homelab reboot, containers healthy in about 24 s, all three workers online, smoke test passed. Not tested: a real power cut with a run in flight, a reboot of the laptop. | [Restart](benchmarks/restart.md) |
"""


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check", action="store_true", help=f"fail if {PAGE} needs regeneration"
    )
    args = parser.parse_args()
    page = ROOT / PAGE
    expected = render(ROOT)
    if not args.check:
        page.write_text(expected, encoding="utf-8", newline="\n")
        return 0

    actual = read(page) if page.is_file() else ""
    if actual == expected:
        return 0

    diff = difflib.unified_diff(
        actual.splitlines(keepends=True),
        expected.splitlines(keepends=True),
        fromfile=PAGE,
        tofile=f"{PAGE} (generated)",
    )
    sys.stderr.writelines(diff)
    print(f"{PAGE} is stale. Run {REGENERATE} to regenerate it.", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
