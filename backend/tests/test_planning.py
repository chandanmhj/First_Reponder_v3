"""Offline tests for prompt assembly and reminder handling."""
from unittest import TestCase
from features.first_responder.planning import REMINDER, remove_duplicate, turn_plan
from features.first_responder.knowledge_base import BCLS_KNOWLEDGE_BASE

HISTORY = [{"role": "assistant", "content": REMINDER + "\nFirst action."}]
PREVIOUS = ("stroke", 1)


class Planning(TestCase):
    def test_initial_call_is_preserved(self):
        _, _, suppress = turn_plan("Emergency", [], (None, None))
        self.assertFalse(suppress)
        self.assertEqual(remove_duplicate(REMINDER, suppress), REMINDER)

    def test_next_uses_active_protocol(self):
        for entry in BCLS_KNOWLEDGE_BASE:
            scenario, step = entry["scenario"], entry["step"]
            status, context, suppress = turn_plan("done, next", HISTORY, (scenario, step))
            self.assertTrue(suppress)
            self.assertIn(f"entry {step}.", status)
            self.assertIn(entry["title"], context)
            self.assertIn("already shown", status)

    def test_remove_only_routine_call(self):
        for line in (REMINDER, "Call 108!", "**Please call an ambulance now.**"):
            self.assertEqual(remove_duplicate(line + "\nNext action.", True), "Next action.")
        for line in ("Call 112 if the situation changes.", "Call 112 and give your location.", REMINDER):
            self.assertEqual(remove_duplicate(line, True), line)

    def test_confirmation_and_followup(self):
        user = {"role": "user", "content": "I already called an ambulance."}
        self.assertTrue(turn_plan(user["content"], [], PREVIOUS)[2])
        self.assertTrue(turn_plan("next", [user], PREVIOUS)[2])

    def test_changed_case_or_image(self):
        for text in ("can't get through", "getting worse", "new incident", "who should I call?"):
            _, context, suppress = turn_plan(text, HISTORY, PREVIOUS)
            self.assertFalse(suppress)
            self.assertFalse(context)
        self.assertFalse(turn_plan("next", HISTORY, PREVIOUS, True)[2])
        self.assertFalse(turn_plan("yes", HISTORY, PREVIOUS)[2])

    def test_reset(self):
        self.assertFalse(turn_plan("next", [], (None, None))[2])

    def test_no_confirmation_required(self):
        for suppress in (True, False):
            for check in ("Have you called 112?", "Did you call an ambulance?",
                          "Please confirm once you've called 108.", "Has anyone called emergency services?"):
                self.assertEqual(remove_duplicate(check + " Next action.", suppress), "Next action.")
                self.assertEqual(remove_duplicate("Next action. " + check, suppress), "Next action.")
        self.assertEqual(remove_duplicate("Call 112 now. Have you called 112?", False), REMINDER)
        self.assertEqual(remove_duplicate("Did you call 112?", False), "")
        for text in ("Is the person responding?", "Did you call 112 and get disconnected?"):
            self.assertEqual(remove_duplicate(text, True), text)
