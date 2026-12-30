"""Run the test suite with python -m unittest -v."""
import unittest
from app import app, VERSION


class CampusTests(unittest.TestCase):
    def setUp(self):
        self.web = app.test_client()

    def test_pages(self):
        for path in ("/", "/attendance", "/gpa"):
            with self.subTest(path=path):
                self.assertEqual(self.web.get(path).status_code, 200)

    def test_marks(self):
        response = self.web.post("/", data={"earned": 425, "total": 500})
        self.assertIn(b"85.00%", response.data)

    def test_zero_total(self):
        self.assertEqual(self.web.post("/", data={"earned": 0, "total": 0}).status_code, 400)

    def test_marks_over_total(self):
        self.assertEqual(self.web.post("/", data={"earned": 51, "total": 50}).status_code, 400)

    def test_attendance(self):
        result = self.web.post("/attendance", data={"attended": 14, "held": 20, "target": 75})
        self.assertIn(b"70.00%", result.data)
        self.assertIn(b"next 4 classes", result.data)

    def test_target_met(self):
        result = self.web.post("/attendance", data={"attended": 15, "held": 20, "target": 75})
        self.assertIn(b"meet your 75% target", result.data)

    def test_unreachable_target(self):
        result = self.web.post("/attendance", data={"attended": 19, "held": 20, "target": 100})
        self.assertIn(b"no longer possible", result.data)

    def test_invalid_attendance(self):
        result = self.web.post("/attendance", data={"attended": 21, "held": 20, "target": 75})
        self.assertEqual(result.status_code, 400)

    def test_weighted_gpa(self):
        result = self.web.post("/gpa", data={"points": [4, 3], "credits": [3, 1]})
        self.assertIn(b"3.75", result.data)

    def test_invalid_grade(self):
        result = self.web.post("/gpa", data={"points": [5], "credits": [3]})
        self.assertEqual(result.status_code, 400)

    def test_missing_course(self):
        self.assertEqual(self.web.post("/gpa", data={}).status_code, 400)

    def exam_result(self, average, weight, goal):
        return self.web.post("/exam", data={"average": average, "weight": weight, "goal": goal})

    def test_exam_example(self):
        self.assertIn(b'href="/exam"', self.web.get("/").data)
        page = self.web.get("/exam")
        self.assertEqual(page.status_code, 200)
        self.assertIn(b"<strong>84.00%</strong>", page.data)

    def test_exam_weighted_score(self):
        result = self.exam_result("72.5", 40, 80)
        self.assertEqual(result.status_code, 200)
        self.assertIn(b"<strong>91.25%</strong>", result.data)

    def test_exam_rounds_up(self):
        result = self.exam_result(70, 30, 71)
        self.assertIn(b"<strong>73.34%</strong>", result.data)

    def test_exam_target_covered(self):
        for goal in (60, 72):
            with self.subTest(goal=goal):
                result = self.exam_result(90, 20, goal)
                self.assertIn(b"<strong>0.00%</strong>", result.data)

    def test_exam_target_out_of_reach(self):
        result = self.exam_result(60, 25, 75)
        self.assertIn(b"Target out of reach", result.data)
        self.assertIn(b"70% overall", result.data)

    def test_exam_perfect_score_needed(self):
        result = self.exam_result(60, 25, 70)
        self.assertIn(b"<strong>100.00%</strong>", result.data)

    def test_exam_weight_limits(self):
        self.assertIn(b"<strong>81.50%</strong>", self.exam_result(0, 100, "81.50").data)
        self.assertIn(b"<strong>100.00%</strong>", self.exam_result(0, "0.01", "0.01").data)

    def test_exam_invalid_entries(self):
        for inputs in [(70, 0, 80), (70, 101, 80), (-1, 50, 60), (70, 25, 101),
                       ("NaN", 30, 80), (70, 30, ""), (70, "30.123", 80)]:
            with self.subTest(inputs=inputs):
                self.assertEqual(self.exam_result(*inputs).status_code, 400)

    def test_health(self):
        result = self.web.get("/health")
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json, {"status": "ok", "version": VERSION})


if __name__ == "__main__":
    unittest.main()
