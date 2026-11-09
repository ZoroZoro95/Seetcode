# Task 2: One-Test-Case Judge (`judge.py`)

Task 2 builds upon the sandboxed execution engine from [Task 1](task1_runner.md) by introducing an automated judging layer. It reads test input and expected output files, delegates containerized execution to `runner.py`, and applies exact string matching to determine an evaluation verdict.

---

## Architecture & Directory Layout

The judge is separated from the execution engine to maintain modularity:
- `runner.py` is responsible for sandboxing, resource limits, and execution status.
- `judge.py` imports `runner.run_python` and handles test case reading and verdict evaluation.

```text
tasks/
├── runner.py
├── judge.py
├── task1_runner.md
├── task2_judge.md
├── NOTES.md
├── examples/
│   ├── hello.py
│   ├── input_sum.py
│   ├── wrong_answer.py
│   ├── runtime_error.py
│   └── infinite_loop.py
└── test_cases/
    └── sum/
        ├── input.txt
        └── expected.txt
```

### Test Case Files

- `test_cases/sum/input.txt`: Contains `"5 7\n"` (UTF-8 encoded).
- `test_cases/sum/expected.txt`: Contains `"12\n"` (UTF-8 encoded).
- `examples/wrong_answer.py`: Deliberately prints `13\n` and exits with code 0 to demonstrate that execution `OK` does not imply verdict `ACCEPTED`.

---

## Interfaces

### 1. Command-Line Interface (CLI)

From within the `tasks/` directory:

```bash
python3 judge.py <source.py> <input.txt> <expected.txt>
```

- `<source.py>`: Path to the Python solution file.
- `<input.txt>`: Path to the test case input file.
- `<expected.txt>`: Path to the expected standard output file.
- The CLI enforces a default execution timeout of 2.0 seconds and prints a single JSON object to `stdout`.

### 2. Programmatic Python API

```python
from pathlib import Path
from judge import judge_one

result = judge_one(
    source_path=Path("examples/input_sum.py"),
    input_path=Path("test_cases/sum/input.txt"),
    expected_output_path=Path("test_cases/sum/expected.txt"),
    timeout_seconds=2.0,
)
```

#### Return Value Schema

`judge_one()` returns a dictionary containing the final verdict and raw execution metrics:

```python
{
    "verdict": str,      # "ACCEPTED" | "WRONG_ANSWER" | "RUNTIME_ERROR" | "TIME_LIMIT_EXCEEDED" | "INTERNAL_ERROR"
    "execution": {
        "status": str,   # "OK" | "RUNTIME_ERROR" | "TIME_LIMIT_EXCEEDED" | "INTERNAL_ERROR"
        "exit_code": int,
        "stdout": str,
        "stderr": str
    }
}
```

---

## Verdict Rules

| Condition | Verdict | Description |
| :--- | :--- | :--- |
| Execution status is not `OK` | Preserved execution status | Propagates `RUNTIME_ERROR`, `TIME_LIMIT_EXCEEDED`, or `INTERNAL_ERROR`. |
| Execution is `OK` and `stdout == expected` | `ACCEPTED` | Program finished cleanly and output matched expected text identically. |
| Execution is `OK` and `stdout != expected` | `WRONG_ANSWER` | Program exited with code 0, but stdout diverged from expected output. |

### Strict Comparison Policy

Comparison is based on **exact string equality**:
- No `.strip()` or trailing whitespace normalization is applied.
- Exact line endings and newlines are compared: `"12"`, `"12 \n"`, and `"12\n\n"` will all produce `WRONG_ANSWER` against an expected `"12\n"`.
- Execution failures always take precedence: if a program produces the correct output but terminates with an uncaught exception, the verdict remains `RUNTIME_ERROR`.

---

## Four Judging Demonstrations

The four recorded demonstrations reflect actual Docker-backed test runs. Each submission invokes `run_python()` exactly once.

### 1. Correct Answer

```bash
python3 judge.py examples/input_sum.py test_cases/sum/input.txt test_cases/sum/expected.txt
```

**Recorded Output:**
```json
{"verdict": "ACCEPTED", "execution": {"status": "OK", "exit_code": 0, "stdout": "12\n", "stderr": ""}}
```
*Validates:* Input file is read, forwarded to the container stdin, and the generated stdout matches `expected.txt` character-for-character.

### 2. Wrong Answer After Successful Execution

```bash
python3 judge.py examples/wrong_answer.py test_cases/sum/input.txt test_cases/sum/expected.txt
```

**Recorded Output:**
```json
{"verdict": "WRONG_ANSWER", "execution": {"status": "OK", "exit_code": 0, "stdout": "13\n", "stderr": ""}}
```
*Validates:* A successful exit code (`0`) with differing output yields `WRONG_ANSWER` rather than `ACCEPTED`.

### 3. Runtime Error Propagation

```bash
python3 judge.py examples/runtime_error.py test_cases/sum/input.txt test_cases/sum/expected.txt
```

**Recorded Output:**
```json
{"verdict": "RUNTIME_ERROR", "execution": {"status": "RUNTIME_ERROR", "exit_code": 1, "stdout": "", "stderr": "Traceback (most recent call last):\n  File \"/code/sum_numbers.py\", line 4, in <module>\n    print(a/b)\n          ~^~\nZeroDivisionError: division by zero\n"}}
```
*Validates:* An unhandled exception propagates `RUNTIME_ERROR` directly to `verdict` with the traceback preserved in `stderr`.

### 4. Time Limit Exceeded & Cleanup

```bash
python3 judge.py examples/infinite_loop.py test_cases/sum/input.txt test_cases/sum/expected.txt
```

**Recorded Output:**
```json
{"verdict": "TIME_LIMIT_EXCEEDED", "execution": {"status": "TIME_LIMIT_EXCEEDED", "exit_code": null, "stdout": "", "stderr": ""}}
```
*Validates:* Timeout triggers `TIME_LIMIT_EXCEEDED` and ensures container cleanup completes without orphaned processes. Verified via:
```bash
docker ps -a --filter 'name=^/judge-dce81f6203314058af3dba68e4c02f9c$' --format '{{.Names}}'
```
(Returned empty output, confirming successful removal).

---

## Design Rationale: Decoupling Runner and Judge

1. **Separation of Responsibilities**:
   - `runner.py` deals strictly with operating system and Docker isolation primitives (cgroups, namespaces, capabilities, timeouts).
   - `judge.py` deals strictly with grading logic, file reading, and test evaluation.
2. **Independent Rule Evolution**:
   - Grading rules (e.g., float precision tolerance, case-insensitive comparison, token-based checking) can change without touching Docker execution logic.
3. **Host-Side Security Boundary**:
   - The test case's expected answer remains safely on the host machine and is never mounted or exposed to the untrusted code running inside the container.

---

## Current Scope & Limitations

- **Single Test Case:** Designed to judge one input/output pair per execution.
- **Uncaught I/O Exceptions:** Non-existent or unreadable input/output paths currently raise standard Python file exceptions rather than formatted JSON error objects.
- **Inherited Runner Constraints:** Inherits all isolation properties and limitations documented in [Task 1](task1_runner.md).

---

## Related Documents

- [Task 1: Sandboxed Python Runner](task1_runner.md)
- [Main Repository README](../README.md)

