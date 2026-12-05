import unittest, tempfile, os
from email import message_from_bytes, policy
from unittest.mock import patch
from engine import extract, rank, draft, startups
from server import capture_email
class EngineTests(unittest.TestCase):
    def setUp(self):
        self.p={"name":"Demo Student","skills":"Python, React, Node.js, PostgreSQL, AI","interests":"AI","goal":"Software engineering internship","project":"Built a flight tracker","city":"Bengaluru"}
    def test_extract(self):
        p=extract("Demo Student\nB.Tech at Example University\nSkills: Python, C++, React\nProject: Built a site")
        self.assertEqual(p["name"],"Demo Student")
        self.assertIn("C++",p["skills"]);self.assertIn("React",p["skills"])
        self.assertIn("University",p["education"])
    def test_rank_and_explain(self):
        items=rank(self.p)
        self.assertEqual(len(items),41)
        self.assertEqual([r["score"] for r in items],sorted([r["score"] for r in items],reverse=True))
        self.assertTrue(all(0<=r["score"]<=100 for r in items))
        self.assertTrue(items[0]["overlap"])
        self.assertEqual(len({r["company"] for r in items}),22)
    def test_empty_profile(self):
        self.assertTrue(all(p["score"]==0 for p in rank({})))
    def test_draft(self):
        person=rank(self.p)[0]; result=draft(self.p,person)
        self.assertIn(person["company"],result["body"]);self.assertIn(self.p["name"],result["body"])
        self.assertIn("Built a flight tracker",result["body"])
        self.assertEqual(result["engine"],"Grounded template")
    def test_model_fallback(self):
        with patch("engine.urllib.request.urlopen",side_effect=OSError):
            self.assertIn("unavailable",draft(self.p,rank(self.p)[0],use_ai=True)["engine"])
    def test_capture_no_external_recipient(self):
        msg=message_from_bytes(capture_email("Subject","Message"),policy=policy.default)
        self.assertEqual(str(msg["To"]),"self@reachpilot.test")
        self.assertEqual(msg["X-ReachPilot-Test"],"true")
    def test_smtp_guard(self):
        with patch.dict(os.environ,{"TEST_EMAIL":"me@example.com","SMTP_USER":"other@example.com"}):
            with self.assertRaises(ValueError):capture_email("Subject","Body",True)
if __name__=="__main__":unittest.main()
