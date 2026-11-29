import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import judge
class TestJudge(unittest.TestCase):
    def test_matching_output(self):
        with TemporaryDirectory() as folder:
            test_dir = Path(folder)
            # print(test_dir)
            #input testcase
            input_path = test_dir/"input.txt"
            input_path.write_text("5 7\n", encoding="utf-8")
            #expected output for the submitted program 
            expected_output_path = test_dir/"expected.txt"
            expected_output_path.write_text("12\n", encoding="utf-8")

            #dictionary holding the mock execution 
            fake_execution = {
                "status" : "OK",
                "exit_code" : 0,
                "stdout" : "12\n",
                "stderr" : ""
            }

            source_path = Path("examples/input_sum.py").resolve()
            #patching the run python function so that is returns the fake output dictionary
            with patch("judge.run_python", return_value = fake_execution) as mock_run:
                result = judge.judge_one(source_path, input_path, expected_output_path, 2)
                #the assertion block
                actual_value = result["verdict"]
                expected_value = "ACCEPTED"
                self.assertEqual(actual_value, expected_value)
    #testing a non matching output 
    def test_wrong_output(self):
        """
        here we would want to test for a verdict wrong, where the mock_output
        is set to  a wrong answer and asserted against 
        """
        with TemporaryDirectory() as folder:
            test_dir = Path(folder)
            input_path = test_dir/"input.txt"
            input_path.write_text("5 7\n", encoding="utf-8")
            expected_output_path = test_dir/"expected.txt"
            expected_output_path.write_text("12\n", encoding="utf-8")
            #dictionary holding the mock execution 
            fake_execution = {
                "status" : "OK",
                "exit_code" : 0,
                "stdout" : "13\n",
                "stderr" : ""
            }
            source_path = Path("examples/input_sum.py").resolve()
            with patch("judge.run_python", return_value = fake_execution) as mock_run:
                result = judge.judge_one(source_path, input_path, expected_output_path, 2)
                actual_value = result["verdict"]
                expected_value = "WRONG_ANSWER"
                self.assertEqual(actual_value,expected_value)
    #testing a missing newline character in the stdout
    def test_missing_final_newline(self):
        """
        we would want to test if stdout is missing a newline char \n and assert for a wrong answer
        """
        with TemporaryDirectory() as folder:
            test_dir = Path(folder)
            input_path = test_dir/"input.txt"
            input_path.write_text("5 7\n", encoding = "utf-8")
            expected_output_path = test_dir/"expected.txt"
            expected_output_path.write_text("12\n", encoding="utf-8")

            fake_execution = {
                "status" : "OK",
                "exit_code" : 0,
                "stdout" : "12",
                "stderr" : "",
            }

            source_path = Path("examples/input_sum.py").resolve()
            with patch("judge.run_python", return_value = fake_execution) as mock_run:
                result = judge.judge_one(source_path, input_path, expected_output_path, 2)
                actual_value = result["verdict"]
                expected_value = "WRONG_ANSWER"
                self.assertEqual(actual_value,expected_value)
    def test_runtime_error_propagates(self):
        """Preserve RUNTIME_ERROR even when stdout matches the expected output."""
        with TemporaryDirectory() as folder:
            test_dir = Path(folder)
            input_path = test_dir/"input.txt"
            input_path.write_text("5 7\n", encoding = "utf-8")
            expected_output_path = test_dir/"expected.txt"
            expected_output_path.write_text("12\n", encoding="utf-8")

            fake_execution = {
                "status" : "RUNTIME_ERROR",
                "exit_code" : 1,
                "stdout" : "12\n",
                "stderr" : "Example runtime error",
            }

            source_path = Path("examples/input_sum.py").resolve()
            with patch("judge.run_python", return_value = fake_execution) as mock_run:
                result = judge.judge_one(source_path, input_path, expected_output_path, 2)
                actual_value = result["verdict"]
                expected_value = "RUNTIME_ERROR"
                self.assertEqual(actual_value,expected_value)
    #test time limit exceeded
    def test_timeout_propagates(self):
        """Preserve TIME_LIMIT_EXCEEDED as the judge verdict when execution times out."""
        with TemporaryDirectory() as folder:
            test_dir = Path(folder)
            input_path = test_dir/"input.txt"
            input_path.write_text("5 7\n", encoding = "utf-8")
            expected_output_path = test_dir/"expected.txt"
            expected_output_path.write_text("12\n", encoding="utf-8")

            fake_execution = {
                "status" : "TIME_LIMIT_EXCEEDED",
                "exit_code" : None,
                "stdout" : "",
                "stderr" : "",
            }

            source_path = Path("examples/input_sum.py").resolve()
            with patch("judge.run_python", return_value = fake_execution) as mock_run:
                result = judge.judge_one(source_path, input_path, expected_output_path, 2)
                actual_value = result["verdict"]
                expected_value = "TIME_LIMIT_EXCEEDED"
                self.assertEqual(actual_value,expected_value)

    def test_internal_error_propagates(self):
        """Preserve INTERNAL_ERROR as the verdict when the runner reports failure."""
        with TemporaryDirectory() as folder:
            test_dir = Path(folder)
            input_path = test_dir / "input.txt"
            input_path.write_text("5 7\n", encoding="utf-8")
            expected_output_path = test_dir / "expected.txt"
            expected_output_path.write_text("12\n", encoding="utf-8")

            fake_execution = {
                "status": "INTERNAL_ERROR",
                "exit_code": None,
                "stdout": "",
                "stderr": "Docker unavailable",
            }

            source_path = Path("examples/input_sum.py").resolve()
            with patch("judge.run_python", return_value=fake_execution):
                result = judge.judge_one(
                    source_path, input_path, expected_output_path, 2
                )
                actual_value = result["verdict"]
                expected_value = "INTERNAL_ERROR"
                self.assertEqual(actual_value, expected_value)
    #run_python called once
    def test_run_python_called_once(self):
        with TemporaryDirectory() as folder:
            test_dir = Path(folder)
            input_path = test_dir / "input.txt"
            input_path.write_text("5 7\n", encoding="utf-8")
            expected_output_path = test_dir / "expected.txt"
            expected_output_path.write_text("12\n", encoding="utf-8")

            fake_execution = {
                "status" : "OK",
                "exit_code" : 0,
                "stdout" : "12\n",
                "stderr" : ""
            }

            source_path = Path("examples/input_sum.py").resolve()
            with patch("judge.run_python", return_value=fake_execution) as mock_run:
                result = judge.judge_one(
                    source_path, input_path, expected_output_path, 2
                )
                mock_run.assert_called_once()
    # Checks whether the judge passes the right information to the runner.
    def test_input_and_timeout_forwarded(self):
        """Forward the exact input-file contents and supplied timeout to the runner.

        assert_called_once_with compares the recorded runner arguments against:
        1. source_path: the source Path supplied to the judge, unchanged.
        2. expected_input: the input-file contents, including all whitespace.
        3. timeout_seconds: the supplied timeout, unchanged (0.75 here).

        The mock records the actual arguments; this test supplies the expected
        values. It also checks that exactly one runner call occurred. The input
        filename and expected-output path are not runner arguments.
        """
        with TemporaryDirectory() as folder:
            test_dir = Path(folder)
            expected_input = " 5 7\n"
            timeout_seconds = 0.75

            input_path = test_dir / "input.txt"
            input_path.write_text(expected_input, encoding="utf-8")
            expected_output_path = test_dir / "expected.txt"
            expected_output_path.write_text("12\n", encoding="utf-8")

            fake_execution = {
                "status": "OK",
                "exit_code": 0,
                "stdout": "12\n",
                "stderr": "",
            }

            source_path = Path("examples/input_sum.py").resolve()
            with patch("judge.run_python", return_value=fake_execution) as mock_run:
                judge.judge_one(
                    source_path, input_path, expected_output_path, timeout_seconds
                )
                mock_run.assert_called_once_with(
                    source_path, expected_input, timeout_seconds
                )

