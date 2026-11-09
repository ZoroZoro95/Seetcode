# Python Docker Runner and One-Test-Case Judge

A learning project that executes Python source files inside secure, restricted Docker containers, supplies standard input, and reports execution results as JSON. An automated judge layer builds upon the runner to evaluate submissions against test cases using exact output comparison.

The project is structured into two main tasks:

- **[Task 1 — Sandboxed Runner (`runner.py`)](tasks/task1_runner.md):** Runs untrusted Python code inside an isolated Docker container with strict CPU, memory, and capability constraints.
- **[Task 2 — One-Test-Case Judge (`judge.py`)](tasks/task2_judge.md):** Wraps the runner to evaluate a submission against expected test output and yields a formal verdict.

---

## Requirements and Setup

- **Python 3** installed on your host system (no third-party packages required).
- **Docker Engine** running locally (e.g., Docker Desktop on macOS).
- **`python:3.13-slim`** base image pulled locally to avoid spending the execution timeout budget on image downloads:

```bash
docker pull python:3.13-slim
```

From the repository root, change directory to `tasks/` before running commands:

```bash
cd tasks
```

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
│   ├── examples/             # Sample Python scripts (hello, loop, errors, etc.)
│   └── test_cases/           # Test input and expected output files
└── theory/                   # Exploratory scripts & learning notes
```

---

## Tasks Overview

### Task 1: Sandboxed Runner (`runner.py`)

The runner executes arbitrary Python programs within an ephemeral, locked-down Docker container. It drops all Linux capabilities, disables network access, enforces memory (128 MB) and CPU limits (0.5 cores), sets a read-only root filesystem, and handles timeouts with forced container cleanup.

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
| `RUNTIME_ERROR` | Script exited with a non-zero exit code (e.g., uncaught exception). |
| `TIME_LIMIT_EXCEEDED` | Execution timed out on the host; container forcibly removed. |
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
| `RUNTIME_ERROR` | Program crashed during execution (traceback in `stderr`). |
| `TIME_LIMIT_EXCEEDED` | Program exceeded the runtime deadline. |
| `INTERNAL_ERROR` | Docker or environment failure occurred. |

📖 **Full Documentation:** See **[Task 2: One-Test-Case Judge](tasks/task2_judge.md)** for test case conventions, exact comparison semantics, and four demonstration test walks.

---

## Additional References

- **[Syntax & Concepts Reference](tasks/NOTES.md):** Explains `sys.argv`, `Path.resolve()`, `subprocess.run`, unique container UUIDs, and Docker flags used across the codebase.
- **[Theory Directory](theory/):** Standalone experiments on process management, argument parsing, and shell safety.
