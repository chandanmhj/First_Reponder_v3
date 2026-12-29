"""From backend run GROQ_API_KEY=test JWT_SECRET_KEY=test python -m unittest discover -s tests."""
import unittest

from pydantic import ValidationError
from features.first_responder.knowledge_base import BCLS_KNOWLEDGE_BASE
from features.first_responder.signals import is_arrival_message, parse_step_tag
from features.hospital_selector.matcher import find_nearest
from features.hospital_selector.models import NearestHospitalRequest
from features.hospital_selector.router import nearest


class Signals(unittest.TestCase):
    def test_directory(self):
        for row in BCLS_KNOWLEDGE_BASE:
            code, step = row["scenario"], row["step"]
            self.assertEqual(parse_step_tag(f"Text [STEP:{code}:{step}]"), ("Text", code, step))

    def test_case_and_spacing(self):
        self.assertEqual(parse_step_tag("Text [step: Burns : 2 ]"), ("Text", "burns", 2))

    def test_reject_bad_tags(self):
        for tag in ("[STEP:burns:4]", "[STEP:stroke:0]", "[STEP:fake:1]",
                    "[STEP:burns:1] [STEP:stroke:2]", "[STEP:stroke:1] example"):
            self.assertEqual(parse_step_tag("Text " + tag)[1:], (None, None))

    def test_arrival(self):
        for message in ("Ambulance arrived!", "the ambulance has arrived.", "  HELP  arrived "):
            self.assertTrue(is_arrival_message(message))
        for message in ("Has the ambulance arrived?", "no ambulance arrived",
                        "If help arrived", "help arrived?", "they arrived yesterday"):
            self.assertFalse(is_arrival_message(message))


class Directory(unittest.IsolatedAsyncioTestCase):
    def test_matches(self):
        for query, code in (("chest pain", "cardiology"), ("child fever", "pediatric"),
                            ("stroke", "neurology"), ("road accident", "orthopedic"),
                            ("fracture", "orthopedic")):
            top = find_nearest(query, 12.9716, 77.5946, 1)[0]
            self.assertIn(code, top["specialties"])

    def test_fallback(self):
        for query in ("burns", "low blood sugar", "snake bite"):
            rows = find_nearest(query, 12.9716, 77.5946, None)
            self.assertTrue(rows)
            self.assertTrue(all(r["emergency"] != "no" and r["relevance_score"] == 0 for r in rows))

    def test_coordinates(self):
        with self.assertRaises(ValidationError):
            NearestHospitalRequest(description="test", lat=91, lng=0)

    async def test_distance_option(self):
        payload = NearestHospitalRequest(description="stroke", lat=12.9716, lng=77.5946, top_n=1)
        result = await nearest(payload, user_id="test")
        self.assertEqual(len(result.results), 1)
        self.assertEqual(result.nearest_emergency.emergency, "yes")
        self.assertAlmostEqual(result.nearest_emergency.distance_km, 0.82, places=2)
