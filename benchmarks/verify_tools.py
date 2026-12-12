"""Small smoke checks for the packaged skill. Run with Python 3.10+."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/project-persona/scripts"


def invoke(*args, expected=0):
    script, *rest = args
    proc = subprocess.run([sys.executable, "-B", str(SCRIPTS/script), *rest],
                          capture_output=True, text=True, timeout=60)
    if proc.returncode != expected:
        raise AssertionError(proc.stdout + proc.stderr)
    return proc


class ToolTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def put(self, name, content):
        path = self.root/name
        path.write_text(content, encoding="utf-8")
        return path

    def test_role_boundary(self):
        invoke("roster.py", "check")
        invoke("roster.py", "brief", "sam-rivera", "--work", "tests")
        denied = invoke("roster.py", "brief", "ivana-kovac", "--work", "backend", expected=1)
        self.assertIn("cannot work", denied.stderr)

    def test_persona_format(self):
        fields = ("id name area role view experience tech knows limit context "
                  "instinct blind_spot probe pass work").split()
        for path in (SCRIPTS.parent / "personas").glob("*.json"):
            with self.subTest(person=path.stem):
                self.assertEqual(list(json.loads(path.read_text(encoding="utf-8"))), fields)

    def test_persona_briefs(self):
        def keys(person, *args):
            return list(json.loads(invoke("roster.py", "brief", person, *args).stdout))

        review = keys("sam-rivera")
        worker = keys("sam-rivera", "--work", "tests")
        for person, lane in (("charles-botensten", "property"), ("terry-davis", "systems"),
                             ("jensen-huang", "platform-strategy"), ("linus-torvalds", "systems")):
            with self.subTest(person=person):
                self.assertEqual(keys(person), review)
                self.assertEqual(keys(person, "--work", lane), worker)

    def test_add_persona(self):
        template = json.loads(invoke("roster.py", "show", "sam-rivera").stdout)
        card = dict(reversed(template.items()))
        card.update(id="test-reviewer", name="Test Reviewer", probe="Check the last available seat.")
        command = ("roster.py", "--project", self.root)
        extra = dict(card, basis="Test", sources=["https://example.org/"])
        rejected = invoke(*command, "add", "personas", self.put("input.json", json.dumps(extra)), expected=1)
        self.assertIn("unexpected", rejected.stderr)
        invoke(*command, "add", "personas", self.put("input.json", json.dumps(card)))
        path = self.root / "skills/personas/test-reviewer.json"
        saved = path.read_text(encoding="utf-8")
        self.assertEqual(json.loads(saved), card)
        self.assertEqual(list(json.loads(saved)), list(template))
        self.assertEqual(invoke(*command, "show", card["id"]).stdout, saved)

    def test_manual_plan(self):
        data = {"budget": 6, "factors": {"device": ["phone","laptop"], "user": ["new","old"],
                "connection": ["slow","fast","offline"]},
                "exclude": [{"user":"new","connection":"offline"}],
                "required": [{"device":"laptop","user":"old","connection":"offline"}]}
        path = self.put("brief.json", json.dumps(data))
        chosen = invoke("matrix.py", path)
        self.assertIn("15/15", chosen.stderr)
        rows = json.loads(chosen.stdout)
        self.assertIn(data["required"][0], rows)
        self.assertFalse(any(row["user"] == "new" and row["connection"] == "offline" for row in rows))
        plan = self.put("plan.json", chosen.stdout)
        invoke("matrix.py", path, "--audit", plan)
        rows[-1] = rows[0]
        self.put("plan.json", json.dumps(rows))
        invoke("matrix.py", path, "--audit", plan, expected=1)
        self.put("brief.json", json.dumps({**data, "budget": 15}))
        invoke("matrix.py", path, expected=1)

    def test_missing_result_key(self):
        src = self.put("slot.py", """def reserve(n):
    if n > 0:
        return {'room': 9}
    return {'error': 'full'}
""")
        fixture = self.put('values.json', '[1]')
        raw = """import json, unittest
from pathlib import Path
from slot import reserve
class Booking(unittest.TestCase):
    def test_room(self):
        for size in json.loads(Path('values.json').read_text()):
            with self.subTest(size=size):
                self.assertEqual(reserve(size)['room'], 9)
"""
        brittle = self.put("broken_field.py", raw)
        check = invoke("challenge.py", src, brittle, "--fixtures", fixture)
        self.assertIn("Test error", check.stdout)
        clear = self.put("correct_field.py", raw.replace("['room']", ".get('room', object())"))
        check = invoke("challenge.py", src, clear, "--fixtures", fixture)
        self.assertIn("0 inconclusive", check.stdout)
        self.assertNotIn("Test error", check.stdout)
        invoke("challenge.py", src, clear, "--fixtures", src, expected=2)

    def test_challenge(self):
        src = self.put("colors.py", """def add(items, color):
    if color in items:
        return 'same'
    if len(items) >= 2:
        return 'full'
    items.append(color)
    return 'saved'
""")
        suite = """import unittest
from colors import add
class Tests(unittest.TestCase):
    def test_first(self):
        self.assertEqual(add([], 'r'), 'saved')
"""
        weak = self.put("test_colors.py", suite)
        self.assertIn("Unchallenged", invoke("challenge.py", src, weak).stdout)
        strong = self.put("strong.py", suite + """
    def test_sequence(self):
        colors = []
        for color, status in zip('rgrb', ['saved', 'saved', 'same', 'full']):
            self.assertEqual(add(colors, color), status)
        self.assertEqual(colors, ['r', 'g'])
""")
        self.assertIn("0 unchallenged, 0 inconclusive", invoke("challenge.py", src, strong).stdout)
        broken = self.put("broken.py", suite.replace("'saved'", "'wrong'"))
        invoke("challenge.py", src, broken, expected=2)


if __name__ == "__main__":
    unittest.main()
