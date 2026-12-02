# Revision notes

## 1. Modules, packages, and classes

### Module

A module is usually one Python file. Our `judge.py` is a module, and so is
`test_judge.py`.

### Package

A package groups modules together. A regular package is a directory containing
an `__init__.py` file.

```text
tests/                  # Regular package
├── __init__.py
└── test_judge.py        # Module inside the package
```

Adding another Python file inside `tests/` adds another module to that package.

### What does `__init__.py` do?

It marks the directory as a regular package. Its code executes when the package
is first imported in a Python process. It can be empty when no package setup is
needed.

For our current command, `python3 -m unittest discover -s tests -v`, the top-level
test file can still be discovered without this marker. Keep the empty file for
the task's requested structure. An empty `__init__.py` does not run the tests.

Python also supports namespace packages without `__init__.py`, so removing this
file does not automatically make every import fail. Namespace packages are
outside the current lesson.

### How can a package expose a class?

Simplified view of the standard-library testing package:

```text
unittest/               # Package directory
├── __init__.py          # Exposes TestCase
└── case.py              # Module defining the TestCase class
```

The initialization file imports the class:

```python
from .case import TestCase
```

Here, `.case` refers to the `case` module within the same package. This makes
the class accessible as `unittest.TestCase`. The package remains a directory;
it exposes a class defined in one of its modules.

### Importing versus inheriting

```python
import unittest

class TestJudge(unittest.TestCase):
    pass
```

- `import unittest` imports the package.
- `unittest.TestCase` selects a class exposed by that package.
- The parentheses in the class definition specify inheritance: `TestJudge`
  inherits testing features, such as `assertEqual`, from `TestCase`.
- `pass` does nothing; this example contains no actual test checks.

Alternatively, import the class directly:

```python
from unittest import TestCase

class TestJudge(TestCase):
    pass
```

Both styles use the same class. Importing a name from a package does not mean
that name must itself be a module: here, `TestCase` is a class.

## 2. `with ... as ...` and temporary directories

### What does the syntax mean?

```python
with TemporaryDirectory() as folder:
    # Work inside the temporary folder here.
    ...
```

- `TemporaryDirectory` is a class from the `tempfile` module. Calling
  `TemporaryDirectory()` creates an object that manages a temporary directory.
- `with` enters a managed block and arranges for its exit handling when the
  block ends, including when code inside raises an exception.
- `as folder` stores the value provided on entry in the variable `folder`.
  Here, that value is the directory path as a string.
- Indentation defines the block. Moving back to the previous indentation ends
  it; this temporary directory and its contents are then removed.

The object managing the block is called a **context manager**. It determines
what happens on entry and exit. `with` does not always mean "delete": for
example, a file context manager closes its file instead.

### Why is `folder` a path rather than the managing object?

The name after `as` receives the value returned by the context manager's
`__enter__()` method. It does not automatically become an alias for the manager.

```python
manager = TemporaryDirectory()

with manager as folder:
    # manager is the managing object.
    # folder is the path string provided by its entry method.
    ...
```

On entry, Python calls `manager.__enter__()` and assigns its return value to
`folder`. For `TemporaryDirectory`, the relevant method is essentially:

```python
def __enter__(self):
    return self.name  # The temporary directory's path string.
```

Therefore, `manager` and `folder` refer to different things: the first is the
object managing the directory; the second is its path string. Another context
manager could return itself or another value instead.

Remember: **the variable after `as` receives what `__enter__()` returns.**

### Small example

```python
from pathlib import Path
from tempfile import TemporaryDirectory

with TemporaryDirectory() as folder:
    test_dir = Path(folder)
    print(test_dir.exists())  # True: the directory exists inside the block.

print(test_dir.exists())      # False: the directory has been removed.
```

`Path(folder)` creates a path object representing the directory that was already
created. It does not create another directory. After cleanup, the path object
still exists, but the directory it refers to is gone.

### Why Task 3 uses it

The task explicitly requires input and expected-output files to be created
inside `TemporaryDirectory`. Each test can prepare its own known file contents
without changing the manual test-case files, and cleanup happens when its block
ends.

Create the **input file** and **expected-output file** there. The actual output
is supplied in the mocked execution dictionary; no actual-output file is needed.

## 3. What an automated test checks

A test prepares a known situation, calls the code under test, and checks the
actual result against an independently chosen expectation.

For the first judge test:

1. Prepare input text `"5 7\n"` and expected text `"12\n"` in temporary files.
2. Supply a runner result with status `"OK"` and stdout `"12\n"`.
3. Call the real judge.
4. Check that its verdict is `"ACCEPTED"`.

`unittest` discovers methods whose names start with `test` in a `TestCase`
subclass. We use the `test_` naming convention. A method containing only `pass`
or setup code can report success without checking any verdict; it still needs
an assertion.

## 4. Assertions check actual versus expected

```python
self.assertEqual(actual_value, expected_value)
```

If the values are equal, execution continues. If they differ, the assertion
raises a test failure that `unittest` records and reports. It does **not** return
`False` when they differ; on success, this assertion returns `None`.

For a matching-output judge test, the actual value is `result["verdict"]` and
the expected value is `"ACCEPTED"`.

Compare the judge's returned verdict, rather than comparing the fake stdout
directly against the expected file. Those two prepared values could match even
if the judge returned the wrong verdict. The assertion must exercise the
behavior we want to protect.

## 5. Mocks and `patch()`

A mock is a replacement whose behavior the test controls. `patch()` temporarily
replaces a name and restores the original when the managed block ends.

```python
from unittest.mock import patch

with patch("judge.run_python", return_value=fake_execution) as mock_run:
    # Call the real judge here.
    ...
```

- `"judge.run_python"` identifies the name to replace.
- `return_value` supplies the execution dictionary returned by the replacement.
- `mock_run` refers to the replacement and can later be used to check its calls.
- The replacement affects the running test; it does not edit a production file.

Our judge imports its runner using `from runner import run_python`. Its function
therefore looks up that name inside the `judge` module. Patch
`judge.run_python`, where the judge uses it, rather than `runner.run_python`.

```text
Normal execution: real judge → real runner → Docker
Unit test:        real judge → mocked runner → prepared execution dictionary
```

Keep the judge real. We supply execution data, not a fabricated verdict. Input
and expected-output files also remain real, so file reading is exercised.

The mocked runner does not parse the input or execute the source file. A test
can therefore pass its verdict check even when the input text contains a typo.
Checking the arguments supplied to the mock is a separate requirement.

### `side_effect` is a keyword argument, not a Python keyword

In a call such as `patch(..., side_effect=responses)`, the name on the left of
`=` is a **keyword argument** used to configure the replacement mock. It is not
a reserved Python keyword such as `if`, `for`, or `return`.

```python
responses = [
    {"verdict": "ACCEPTED"},
    {"verdict": "RUNTIME_ERROR"},
]

with patch("judge.judge_one", side_effect=responses) as mock_one:
    # Call the real judge_many here.
    ...
```

- `side_effect` on the left selects the mock's sequential-response behavior.
- `responses` on the right is our variable containing the chosen values. That
  variable could have another name; its name does not configure the mock.
- With this list, the first call returns the acceptance dictionary and the
  second returns the runtime-error dictionary.
- A third call raises `StopIteration` because the list has no third response.
  For this stopping test, that helps expose an unexpected extra call.

### `return_value` versus `side_effect`

| Configuration | What each call receives |
| --- | --- |
| `return_value=responses` | The entire list on every call |
| `side_effect=responses` | The next list item on each successive call |

Our `judge_many()` expects each `judge_one()` call to return one dictionary.
Returning the whole list instead causes an error when the judge tries to read
`result["verdict"]` from that list.

If the list variable itself is named `side_effect`, the valid configuration is
`side_effect=side_effect`: the left side names the configuration argument, and
the right side names the variable. Calling the variable `responses` makes that
distinction easier to read.

## 6. Paths, file contents, and UTF-8

| Value | Meaning |
| --- | --- |
| `source_path` | Address of the submitted Python file |
| `input_path` | Address of a file containing test input |
| `input_text` | Contents read from that input file; supplied as stdin |
| `expected_output_path` | Address of the known-answer file |
| `expected_output_text` | Contents read from the known-answer file |

The expected file is prepared before execution. Actual stdout is captured
separately; the expected file does not change to match a wrong answer.

In our tests, use the existing `examples/input_sum.py` as the source path. No
new `submission.py` is needed. The mocked runner will not execute that file.

```python
input_path = test_dir / "input.txt"
input_path.write_text("5 7\n", encoding="utf-8")
```

For a `Path` object, `/` joins path components. Constructing the path does not
create the file; `write_text()` writes its contents.

UTF-8 is a text encoding: a rule for representing characters as bytes. Writing
encodes the string into file bytes; reading decodes those bytes into a string.
Use the same encoding when writing the test files and reading them in the judge.

Common corrections:

- `"\n"` represents a newline; `"/n"` is a literal slash followed by `n`.
- `"12\n"` has one final newline. `"12\n\n"` also has a blank line afterward.
- Dictionary key `"stdout"` is a string. Unquoted `stdout` asks Python for a
  variable with that name.
- Exact output comparison distinguishes `"12"` from `"12\n"`. Do not use
  `.strip()` to make them equal.

## 7. Imports and running the tests

Imports use module names and Python's import search path. With this command
run from inside `tasks`, that working directory is on the search path, so a test
inside `tests/` can use `import judge` to find `tasks/judge.py`:

```bash
python3 -m unittest discover -s tests -v
```

Python does not automatically search every parent folder. Directly running a
test file can give different import behavior from this discovery command.

For filesystem paths on macOS, `./` means the current directory and `../` means
the parent directory. On Windows, `.\` is a current-directory form. These are
file-path forms, not Python import statements.

Run just the first test from inside `tasks` with:

```bash
python3 -m unittest tests.test_judge.TestJudge.test_matching_output -v
```
