# Python Docker Runner and One-Test-Case Judge

A learning project that executes Python source files inside restricted Docker containers, supplies standard input, and reports execution results as JSON. A judge layer builds upon the runner to evaluate submissions against test cases using exact output comparison. These restrictions do not establish a complete security boundary for hostile code.

The project currently covers three tasks:

- **[Task 1 — Sandboxed Runner (`runner.py`)](tasks/task1_runner.md):** Runs untrusted Python code inside an isolated Docker container with strict CPU, memory, and capability constraints.
- **[Task 2 — One-Test-Case Judge (`judge.py`)](tasks/task2_judge.md):** Wraps the runner to evaluate a submission against expected test output and yields a formal verdict.
- **[Task 3 — Automated Judge Tests](#task-3-automated-judge-tests-complete):** Tests judge decisions without Docker. Complete: all 8 required checks are implemented and passing.

---

## Requirements and Setup

- **Python 3** installed on your host system (no third-party packages required).
- **Docker Engine** running locally (e.g., Docker Desktop on macOS) for actual submission execution.
- **`python:3.13-slim`** base image pulled locally to avoid spending the execution timeout budget on image downloads:

```bash
docker pull python:3.13-slim
```

From the repository root, change directory to `tasks/` before running commands:

```bash
cd tasks
```

The Task 3 unit tests require only Python's standard library. Docker does not
need to be installed or running for those tests; no `pytest` installation is
needed.

---

## Repository Structure

```text
SidCode/
├── README.md                 # Main overview and quickstart (this file)
├── tasks/
│   ├── runner.py             # Task 1: Sandboxed execution engine
│   ├── judge.py              # Task 2: Single-test-case judge
│   ├── task1_runner.md       # Task 1 detailed documentation & execution checks
│   ├── task2_judge.md        # Task 2 detailed documentation & verdict rules
│   ├── NOTES.md              # Python & Docker concepts reference
│   ├── REVISION_NOTES.md     # Definitions and examples from the learning sessions
│   ├── tests/                # Task 3: Unit tests; no Docker execution
│   │   ├── __init__.py
│   │   └── test_judge.py
│   ├── examples/             # Sample Python scripts (hello, loop, errors, etc.)
│   └── test_cases/           # Test input and expected output files
└── theory/                   # Exploratory scripts & learning notes
```

---

## Tasks Overview

### Task 1: Sandboxed Runner (`runner.py`)

The runner executes Python programs within an ephemeral, restricted Docker container. It drops all Linux capabilities, disables external container networking, enforces a RAM limit of 128 MiB and a CPU limit of 0.5 cores, sets a read-only root filesystem, and attempts forced container removal after a host timeout.

#### Quick Usage (CLI)

```bash
python3 runner.py <source.py> "<stdin>"
```

Example:

```bash
python3 runner.py examples/hello.py ""
```

**Output:**
```json
{"status": "OK", "exit_code": 0, "stdout": "Hello user\n", "stderr": ""}
```

#### Status Values

| Status | Meaning |
| :--- | :--- |
| `OK` | Script ran to completion with exit code `0`. |
| `RUNTIME_ERROR` | Non-zero exit classified as a user-code failure, except for codes 125–127 under the runner's basic policy. |
| `TIME_LIMIT_EXCEEDED` | Host waiting limit expired; forced container cleanup was attempted. Check diagnostics if cleanup failed. |
| `INTERNAL_ERROR` | Docker failed to start or returned special Docker error codes (125–127). |

📖 **Full Documentation:** See **[Task 1: Sandboxed Python Runner](tasks/task1_runner.md)** for detailed container security parameters, all four execution checks, and timeout cleanup verification.

---

### Task 2: One-Test-Case Judge (`judge.py`)

The judge reuses `runner.run_python` to test submitted code against reference data. It reads input from `input.txt`, pipes it to the runner, and performs strict string comparison between the generated `stdout` and `expected.txt` to return an evaluation verdict alongside raw execution metadata.

#### Quick Usage (CLI)

```bash
python3 judge.py <source.py> <input.txt> <expected.txt>
```

Example:

```bash
python3 judge.py examples/input_sum.py test_cases/sum/input.txt test_cases/sum/expected.txt
```

**Output:**
```json
{"verdict": "ACCEPTED", "execution": {"status": "OK", "exit_code": 0, "stdout": "12\n", "stderr": ""}}
```

#### Verdict Values

| Verdict | Meaning |
| :--- | :--- |
| `ACCEPTED` | Execution status was `OK` and `stdout` matched expected text character-for-character. |
| `WRONG_ANSWER` | Execution status was `OK`, but `stdout` differed from expected text. |
| `RUNTIME_ERROR` | Runner reported a user-code execution failure; a traceback is not required. |
| `TIME_LIMIT_EXCEEDED` | Runner's host waiting limit expired; the budget includes startup. |
| `INTERNAL_ERROR` | Docker or environment failure occurred. |

📖 **Full Documentation:** See **[Task 2: One-Test-Case Judge](tasks/task2_judge.md)** for test case conventions, exact comparison semantics, and four demonstration test walks.

---

## Additional References

- **[Syntax & Concepts Reference](tasks/NOTES.md):** Explains `sys.argv`, `Path.resolve()`, `subprocess.run`, unique container UUIDs, and Docker flags used across the codebase.
- **[Revision Notes](tasks/REVISION_NOTES.md):** Short explanations of packages, context managers, temporary files, imports, mocks, and assertions.
- **[Theory Directory](theory/):** Standalone experiments on process management, argument parsing, and shell safety.

---

## Task 3: Automated Judge Tests (complete)

The tests in `tasks/tests/test_judge.py` call the real `judge.judge_one()` while
patching `judge.run_python`. The replacement returns a prepared execution
dictionary, so the judge's decision logic is tested without launching Docker.
Each test creates real input and expected-output files inside a
`TemporaryDirectory`, which removes those files when its block ends.

### Run all implemented tests

From the repository root:

```bash
cd tasks
python3 -m unittest discover -s tests -v
```

Run only the matching-output test from inside `tasks`:

```bash
python3 -m unittest tests.test_judge.TestJudge.test_matching_output -v
```

### Current coverage

| Required check | Progress |
| --- | --- |
| `OK` plus matching output gives `ACCEPTED` | Passing: `test_matching_output` |
| `OK` plus different output gives `WRONG_ANSWER` | Passing: `test_wrong_output` |
| Missing final newline gives `WRONG_ANSWER` | Passing: `test_missing_final_newline` |
| `RUNTIME_ERROR` propagates | Passing: `test_runtime_error_propagates` |
| `TIME_LIMIT_EXCEEDED` propagates | Passing: `test_timeout_propagates` |
| `INTERNAL_ERROR` propagates | Passing: `test_internal_error_propagates` |
| Runner is called exactly once | Passing: `test_run_python_called_once` |
| Input-file contents and timeout are forwarded correctly | Passing: `test_input_and_timeout_forwarded` |

All eight tests passed in review with external process launches blocked, and
the documented discovery command also passes.
The missing-newline case compares fake stdout `"12"` against expected `"12\n"`;
it protects the exact-comparison rule from accidental whitespace cleanup.

The forwarding test also checks that leading whitespace and the final newline
are preserved and that a supplied timeout of `0.75` reaches the runner unchanged.
It uses `assert_called_once_with` to inspect the actual recorded call.

Task 3 is complete: all eight required checks are implemented and passing.
These unit tests check judge behavior; real Docker execution and cleanup are
covered separately by the Task 1 and Task 2 demonstrations.
