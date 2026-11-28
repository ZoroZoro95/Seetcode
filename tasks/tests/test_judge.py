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



            





            



        
