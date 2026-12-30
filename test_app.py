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

    def test_health(self):
        result = self.web.get("/health")
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json, {"status": "ok", "version": VERSION})


if __name__ == "__main__":
    unittest.main()
