import os
import sys
import unittest
import cv2

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

os.environ.setdefault("USE_SQLITE_FALLBACK", "true")
os.environ.setdefault("DB_CONNECT_RETRIES", "1")
os.environ.setdefault("DB_CONNECT_TIMEOUT", "1")

from app import create_app  # noqa: E402
from app.services.density_engine import DensityEngine  # noqa: E402
from app.services.tracker import VehicleTracker  # noqa: E402
from app.services.yolo_detector import YoloDetector  # noqa: E402
from app.models.traffic_record import CongestionLevel  # noqa: E402


class SmartTrafficApiTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app()
        cls.app.config["TESTING"] = True
        cls.client = cls.app.test_client()

    def _login(self, email, password):
        res = self.client.post("/api/auth/login", json={"email": email, "password": password})
        self.assertEqual(res.status_code, 200, res.get_json())
        return res.get_json()["token"]

    def test_01_health_and_auth_guards(self):
        res = self.client.get("/api/health")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.get_json()["status"], "ok")

        res_unauth = self.client.get("/api/cameras")
        self.assertEqual(res_unauth.status_code, 401)

    def test_02_rbac_and_camera_crud(self):
        admin_token = self._login("admin@smartcity.gov", "admin123")
        viewer_token = self._login("viewer@smartcity.gov", "viewer123")

        # Viewer cannot create camera
        res_forbidden = self.client.post(
            "/api/cameras",
            headers={"Authorization": f"Bearer {viewer_token}"},
            json={"name": "Blocked Cam", "location": "Test"},
        )
        self.assertEqual(res_forbidden.status_code, 403)

        # Admin creates, updates, and deletes camera
        res_create = self.client.post(
            "/api/cameras",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "name": "Test Junction",
                "location": "Sector 9",
                "source_type": "VIDEO_FILE",
                "source_url": "videos/sample_traffic.mp4",
                "latitude": 40.75,
                "longitude": -73.99,
                "capacity": 45,
            },
        )
        self.assertEqual(res_create.status_code, 201)
        cam_id = res_create.get_json()["camera"]["id"]

        res_update = self.client.put(
            f"/api/cameras/{cam_id}",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={"capacity": 55},
        )
        self.assertEqual(res_update.status_code, 200)
        self.assertEqual(res_update.get_json()["camera"]["capacity"], 55)

        res_delete = self.client.delete(
            f"/api/cameras/{cam_id}",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        self.assertEqual(res_delete.status_code, 200)

    def test_03_settings_api(self):
        op_token = self._login("operator@smartcity.gov", "operator123")
        viewer_token = self._login("viewer@smartcity.gov", "viewer123")

        res_get = self.client.get(
            "/api/settings",
            headers={"Authorization": f"Bearer {viewer_token}"},
        )
        self.assertEqual(res_get.status_code, 200)
        original = res_get.get_json()["settings"]

        # Viewer cannot update settings
        res_forbidden = self.client.put(
            "/api/settings",
            headers={"Authorization": f"Bearer {viewer_token}"},
            json={"processing_fps": 30},
        )
        self.assertEqual(res_forbidden.status_code, 403)

        # Operator updates settings
        res_put = self.client.put(
            "/api/settings",
            headers={"Authorization": f"Bearer {op_token}"},
            json={"confidence_threshold": 0.45, "processing_fps": 15, "default_road_capacity": 35},
        )
        self.assertEqual(res_put.status_code, 200)
        self.assertEqual(res_put.get_json()["settings"]["confidence_threshold"], 0.45)

        # Restore original settings
        self.client.put(
            "/api/settings",
            headers={"Authorization": f"Bearer {op_token}"},
            json=original,
        )

    def test_04_analytics_traffic_and_alerts(self):
        token = self._login("admin@smartcity.gov", "admin123")
        headers = {"Authorization": f"Bearer {token}"}

        res_summary = self.client.get("/api/traffic/summary", headers=headers)
        self.assertEqual(res_summary.status_code, 200)
        self.assertIn("total_cameras", res_summary.get_json())

        res_csv = self.client.get("/api/traffic/export", headers=headers)
        self.assertEqual(res_csv.status_code, 200)
        self.assertIn("text/csv", res_csv.content_type)
        self.assertIn(b"Total Vehicles", res_csv.data)

        res_analytics = self.client.get("/api/analytics?range=7days&camera_id=1", headers=headers)
        self.assertEqual(res_analytics.status_code, 200)
        self.assertIn("congestion_events", res_analytics.get_json()["summary"])

        res_bad_alert = self.client.get("/api/alerts?status=INVALID", headers=headers)
        self.assertEqual(res_bad_alert.status_code, 400)

    def test_05_cv_pipeline_on_sample_video(self):
        density_engine = DensityEngine(default_capacity=30)
        self.assertEqual(density_engine.classify_congestion(15.0), CongestionLevel.LOW)
        self.assertEqual(density_engine.classify_congestion(90.0), CongestionLevel.CRITICAL)

        sample_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "videos", "sample_traffic.mp4"))
        self.assertTrue(os.path.exists(sample_path))

        cap = cv2.VideoCapture(sample_path)
        ret, frame = cap.read()
        cap.release()
        self.assertTrue(ret)

        detector = YoloDetector()
        tracker = VehicleTracker()
        dets = detector.detect(frame)
        tracked = tracker.update(dets)
        self.assertGreater(len(tracked), 0)
        self.assertTrue(all("tracking_id" in d for d in tracked))


if __name__ == "__main__":
    unittest.main()
