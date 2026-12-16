from tests import test_alpha


class Sync(test_alpha.unittest.TestCase):
    setUp = test_alpha.Alpha.setUp

    def test_concurrent_profile(self):
        p = self.client.post("/api/demo", json={}).raise_for_status().json()
        url = "/api/1/profile"
        body = {k: p[k] for k in ("building", "name", "contractor", "section", "package")}
        body.update(expected_version=p["recorded"], contractor="DEMO Excel")
        saved = self.client.post(url, json=body).raise_for_status().json()
        self.assertNotIn("expected_version", saved)
        self.assertEqual(saved["events"], p["events"])
        self.assertEqual(self.client.post(url, json=body | {"contractor": "Web"}).status_code, 409)
        self.assertEqual(self.client.get("/api/1").json(), saved)
        self.assertEqual(len(self.client.get("/api/1/revisions").json()), 2)
        self.assertEqual(self.client.get("/api/1/draft/minutes.pdf",
                         params=dict(code=p["rows"][0]["code"], version=p["recorded"])).status_code, 409)
