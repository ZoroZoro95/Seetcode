# Task 1: Sandboxed Python Runner (`runner.py`)

Task 1 implements a secure Python code execution engine using Docker isolation. It accepts a single Python file, runs it inside an unprivileged, resource-constrained container, streams standard input, enforces a strict execution deadline, and reports structured execution metrics as JSON.

---

## Requirements and Prerequisites

Before running the runner, ensure:
1. **Python 3** is installed on the host system (no third-party Python packages required).
2. **Docker Engine** is running (e.g., Docker Desktop on macOS).
3. The base image `python:3.13-slim` is pulled locally so image downloads do not eat into the execution timeout budget:
   ```bash
   docker pull python:3.13-slim
   ```

From the repository root, switch to the `tasks` directory:
```bash
cd tasks
```

---

## Interfaces

### 1. Command-Line Interface (CLI)

```bash
python3 runner.py <source.py> "<stdin>"
```

- `<source.py>`: Path to a valid, existing `.py` file.
- `"<stdin>"`: The input string passed to the container's standard input. Quotes preserve spaces inside a single argument. Pass `""` for empty input.
- **Validation**: If argument count is invalid, or if the source file does not exist or lacks a `.py` extension, an error message is printed to `stderr` and the script exits with code `1` without launching Docker.

### 2. Programmatic Python API

The runner exposes a reusable function for downstream consumers (such as `judge.py`):

```python
from pathlib import Path
from runner import run_python

result = run_python(
    source_path=Path("examples/hello.py"),
    stdin="",
    timeout_seconds=2.0,
)
```

#### Return Value Schema

`run_python()` returns a dictionary:

```python
{
    "status": str,       # "OK" | "RUNTIME_ERROR" | "TIME_LIMIT_EXCEEDED" | "INTERNAL_ERROR"
    "exit_code": int,    # Process return code, or None on host-side timeout / launch failure
    "stdout": str,       # Captured standard output
    "stderr": str        # Captured standard error or diagnostic message
}
```

---

## Four Execution Checks

These test cases verify the four primary execution paths handled by `runner.py`.

### 1. Normal Execution

Executes standard Python code that runs successfully to completion.

```bash
python3 runner.py examples/hello.py ""
```

**Recorded Result:**
```json
{"status": "OK", "exit_code": 0, "stdout": "Hello user\n", "stderr": ""}
```

*Verifies:* The source file is mounted read-only, runs inside the container, and captures `stdout` in the JSON result.

### 2. Standard Input and Calculation

Passes input data via standard input and verifies computational output.

```bash
python3 runner.py examples/input_sum.py "5 7"
```

**Recorded Result:**
```json
{"status": "OK", "exit_code": 0, "stdout": "12\n", "stderr": ""}
```

*Verifies:* Standard input is piped into the container's `stdin` via `subprocess.run(..., input=stdin)`. The script reads two space-separated integers and prints their sum.

### 3. User-Code Runtime Error

Handles unhandled exceptions in the user's submitted program.

```bash
python3 runner.py examples/runtime_error.py ""
```

**Recorded Result:**
```json
{"status": "RUNTIME_ERROR", "exit_code": 1, "stdout": "", "stderr": "Traceback (most recent call last):\n  File \"/code/sum_numbers.py\", line 4, in <module>\n    print(a/b)\n          ~^~\nZeroDivisionError: division by zero\n"}
```

*Verifies:* A crash (such as division by zero) sets `status` to `RUNTIME_ERROR`, retains the non-zero `exit_code`, and captures Python's traceback in `stderr`. Note that `/code/sum_numbers.py` is the container's mount destination, so it appears in the traceback.

### 4. Timeout and Cleanup

Terminates runaway processes or infinite loops.

```bash
python3 runner.py examples/infinite_loop.py ""
```

**Recorded Result:**
```json
{"status": "TIME_LIMIT_EXCEEDED", "exit_code": null, "stdout": "", "stderr": ""}
```

*Verifies:* A silent infinite loop exceeding the host's timeout limit (2 seconds) triggers a `TimeoutExpired` exception, sets status to `TIME_LIMIT_EXCEEDED`, and executes a forced Docker cleanup. The total duration took ~2.11s including cleanup.

---

## Container Cleanup and Verification

When a host timeout expires, killing the host `docker run` client does **not** guarantee the engine-managed container has stopped. `runner.py` prevents orphaned container leaks by:

1. Generating a unique UUID-based container name for each run:
   ```python
   container_name = f"judge-{uuid.uuid4().hex}"
   ```
2. Issuing a forced removal command upon timeout within a dedicated 3-second budget:
   ```python
   subprocess.run(["docker", "rm", "-f", container_name], timeout=3)
   ```

### Verifying Container Removal

To confirm cleanup succeeded on a specific container:

```bash
docker ps -a --filter 'name=^/judge-9571a1616c49462dafa3d93d7194df62$' --format '{{.Names}}'
```
*Expected output:* Empty (no running or stopped container found).

For manual validation before and after running tests:

```bash
# Check before running
docker ps -a --filter 'name=^/judge-' --format '{{.Names}}\t{{.Status}}'

# Execute timeout test
python3 runner.py examples/infinite_loop.py ""

# Check after running
docker ps -a --filter 'name=^/judge-' --format '{{.Names}}\t{{.Status}}'
```

> **Note:** `docker ps` lists only active containers, whereas `docker ps -a` includes exited/stopped containers. Using `-a` ensures stopped containers do not linger.

---

## Container Security Settings

To mitigate security risks from running untrusted code, `runner.py` applies the following Docker restrictions:

| Flag / Setting | Purpose & Security Impact |
| :--- | :--- |
| `--rm` | Automatically cleans up the container upon natural exit (keeps base image intact). |
| `--name judge-<UUID>` | Assigns a deterministic, unique name to enable targeted `docker rm -f` cleanup on timeouts. |
| `-i` | Keeps `stdin` open so the host process can stream input to the user program. |
| `-v <source>:/code/sum_numbers.py:ro` | Mounts only the submitted script as a read-only (`:ro`) file inside the container. |
| `--network none` | Disables network interfaces except loopback (`lo`), blocking internet/outbound communication. |
| `--memory 128m` | Restricts RAM usage to 128 MiB to prevent memory exhaustion attacks. |
| `--cpus 0.5` | Limits CPU quota to approximately half a core to prevent CPU starvation. |
| `--pids-limit 32` | Limits maximum concurrent processes/threads to 32 to prevent fork bombs. |
| `--read-only` | Sets the container root filesystem to completely read-only. |
| `--user 65534:65534` | Runs execution as `nobody:nogroup`, avoiding root privileges inside the container. |
| `--cap-drop ALL` | Strips all Linux capabilities (prevents mounting, packet crafting, etc.). |
| `--security-opt no-new-privileges` | Blocks processes from escalating privileges via setuid/setgid binaries. |
| `--tmpfs /tmp:size=16m` | Provides a small, RAM-backed writable scratch space at `/tmp` (necessary because rootfs is read-only). |
| `python -B` | Prevents Python from writing `.pyc` bytecode files into the container. |

---

## Status Classification and Limitations

### Status Mapping

| Status | Condition |
| :--- | :--- |
| `OK` | Container process completed with return code `0`. |
| `RUNTIME_ERROR` | Container process exited with non-zero exit code (excluding 125, 126, 127). |
| `TIME_LIMIT_EXCEEDED` | Host execution exceeded `timeout_seconds`. |
| `INTERNAL_ERROR` | Docker execution failed to start (`OSError`), or Docker returned exit codes `125`, `126`, or `127`. |

### Known Limitations

- **Docker Exit Code Ambiguity:** Docker uses exit code 125 (Docker daemon error), 126 (container command cannot be invoked), and 127 (command not found). If user code intentionally exits with 125–127, it will be classified as `INTERNAL_ERROR`.
- **Startup Overhead:** The host timeout includes container creation and startup overhead, not strictly submitted code execution time.
- **Output Truncation:** Submissions with unbounded stdout before timing out currently have output discarded upon timeout.
- **Hostile Sandbox Scope:** While restricted, these settings represent basic defense-in-depth for a learning project and are not a substitute for microVM-based isolation (e.g., Firecracker / gVisor) for arbitrary adversarial code.

---

## Related Documents

- [Task 2: One-Test-Case Judge](task2_judge.md)
- [Runner Notes & Python Syntax Reference](NOTES.md)
- [Main Repository README](../README.md)

