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

    def test_batch_version_and_scope(self):
        from io import BytesIO
        import json
        from zipfile import ZipFile

        p = self.client.post("/api", json=self.data).raise_for_status().json()
        code = p["rows"][0]["code"]
        current = self.client.post("/api/1/checklist", json=dict(
            code=code, zone="A", required=["material"])).raise_for_status().json()

        def get(indices, version=current["recorded"]):
            return self.client.get("/api/1/batch.zip", params=dict(indices=indices, version=version))

        self.assertEqual(get("0", p["recorded"]).status_code, 409)
        for invalid in ["", "-1", "0,0", "999999", "1.2"]:
            self.assertEqual(get(invalid).status_code, 400)
        with ZipFile(BytesIO(get("0").raise_for_status().content)) as z:
            review = z.read("Kiem-tra-ban-nhap.html").decode()
            self.assertIn("Thiếu ngày nghiệm thu", review)
            manifest = json.loads(z.read("Doi-chieu.json"))
            self.assertEqual(manifest["codes"], [code])
            self.assertEqual(manifest["checklists"][0]["missing"], ["material"])
        self.assertEqual(self.client.get("/api/1").json(), current)
