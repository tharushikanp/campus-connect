import tempfile, os, unittest

folder = tempfile.TemporaryDirectory()
os.environ["CAMPUS_DATA"] = folder.name
from app import app, connect


class CampusTests(unittest.TestCase):
    def setUp(self):
        app.testing = True
        self.c = app.test_client()
        self.c.get("/login")
        self.user(2)

    def user(self, id):
        with self.c.session_transaction() as s:
            s["uid"] = id

    def post(self, path, **fields):
        with self.c.session_transaction() as s:
            fields["csrf"] = s["token"]
        return self.c.post(path, data=fields, follow_redirects=True)

    def test_permissions(self):
        for path in ["/new/events", "/new/news", "/edit/1"]:
            self.assertEqual(self.c.get(path).status_code, 403)
        self.assertEqual(self.post("/item/1/delete").status_code, 403)
        self.assertEqual(self.c.post("/item/1/leave").status_code, 400)

    def test_group(self):
        self.assertEqual(self.post("/item/5/post", message="hello").status_code, 403)
        self.post("/item/5/join")
        self.assertIn(b"hello", self.post("/item/5/post", message="hello").data)
        self.assertNotIn(b"hello", self.post("/item/5/leave").data)

    def test_seats(self):
        self.user(1)
        data = dict(
            title="Demo", place="Lab", body="test", starts="2099-01-01T12:00", cap=2
        )
        url = self.post("/new/events", **data).request.path
        self.post(url + "/join")
        self.post(url + "/join")
        self.user(2)
        self.assertIn(b"2 of 2", self.post(url + "/join").data)
        self.assertIn(b"All places", self.post(url + "/join").data)
        self.assertIn(b"1 of 2", self.post(url + "/leave").data)
        self.user(1)
        self.assertEqual(self.post(url + "/delete").status_code, 200)
        self.assertEqual(self.c.get(url).status_code, 404)

    def test_auth(self):
        self.post("/logout")
        data = dict(email="demo@example.org", password="NewDemo123")
        self.post("/signup", name="Sam", **data)
        self.assertIn(b"Hello, Sam", self.post("/login", **data).data)

    def test_notice(self):
        self.user(1)
        data = dict(title="Holiday", place="Office", body="Closed")
        url = self.post("/new/news", **data).request.path
        data["body"] = "Reopened"
        self.assertIn(b"Reopened", self.post(url.replace("item", "edit"), **data).data)
        self.post(url + "/delete")
