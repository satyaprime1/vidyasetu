"""Comprehensive unit and API tests for Unified Notification and Event Management."""

import os
import tempfile
import unittest

from app import create_app
from config import Config
from database import get_db_connection
from services.notification_service import (
    NotificationError,
    create_notification,
    get_notification_preferences,
    list_student_notifications,
    mark_all_notifications_read,
    mark_notification_read,
    sync_student_notifications_from_events,
    update_notification_preferences,
)
from tests.auth_test_helper import provision_and_login


class TestNotificationEngine(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmpdir.name, "notifications.db")

        class TestCfg(Config):
            DATABASE_PATH = self.db_path
            TESTING = True
            INTERNAL_SERVICE_API_KEY = "test-internal-service-key"

        self.app = create_app(TestCfg)
        self.client = self.app.test_client()

        conn = get_db_connection(self.db_path)
        try:
            conn.execute(
                """
                INSERT INTO revision_schedule (
                    student_id, topic, topic_key, subject, scheduled_date, status
                )
                VALUES ('stu-1', 'Linear Equations', 'topic:linear equations', 'Mathematics', '2026-12-10', 'scheduled')
                """
            )
            conn.execute(
                """
                INSERT INTO activity_events (
                    event_id, student_id, event_type, entity_type, entity_id, client_timestamp, sync_status
                )
                VALUES ('ev-conflict-1', 'stu-1', 'progress_update', 'lesson', '1', '2026-12-11T10:00:00Z', 'conflict')
                """
            )
            conn.commit()
        finally:
            conn.close()

        self.stu1_headers = provision_and_login(self.app, student_id="stu-1", role="student")["headers"]
        self.stu2_headers = provision_and_login(self.app, student_id="stu-2", role="student")["headers"]

    def tearDown(self):
        self.tmpdir.cleanup()

    def test_preferences_dedup_event_sync_and_read_state(self):
        prefs = get_notification_preferences(self.db_path, "stu-1")
        self.assertTrue(prefs["revision_reminders_enabled"])

        # Event-driven sync generates 2 notifications (1 overdue revision + 1 sync conflict)
        sync1 = sync_student_notifications_from_events(
            self.db_path, "stu-1", reference_date="2026-12-15"
        )
        self.assertEqual(sync1["created_count"], 2)

        # Replay is strictly deduplicated
        sync2 = sync_student_notifications_from_events(
            self.db_path, "stu-1", reference_date="2026-12-15"
        )
        self.assertEqual(sync2["created_count"], 0)
        self.assertEqual(sync2["deduplicated_count"], 2)

        # Mute sync alerts and verify suppression
        updated_prefs = update_notification_preferences(
            self.db_path,
            "stu-1",
            {"sync_alerts_enabled": False, "quiet_hours_start": "22:00", "quiet_hours_end": "07:00"},
        )
        self.assertFalse(updated_prefs["sync_alerts_enabled"])
        suppressed = create_notification(
            self.db_path,
            "stu-1",
            notification_type="sync_conflict",
            title="Suppressed",
            message="Should not store",
            dedup_key="suppressed-1",
        )
        self.assertTrue(suppressed["suppressed"])
        self.assertFalse(suppressed["created"])

        # List, mark single read, mark all read
        listed = list_student_notifications(self.db_path, "stu-1", unread_only=True)
        self.assertEqual(listed["unread_count"], 2)
        first_id = listed["notifications"][0]["id"]

        marked = mark_notification_read(self.db_path, first_id, "stu-1")
        self.assertTrue(marked["is_read"])

        with self.assertRaises(NotificationError) as err_ctx:
            mark_notification_read(self.db_path, first_id, "stu-2")
        self.assertEqual(err_ctx.exception.status_code, 403)

        all_res = mark_all_notifications_read(self.db_path, "stu-1")
        self.assertEqual(all_res["marked_read_count"], 1)

    def test_notification_api_endpoints_and_security(self):
        self.assertEqual(self.client.get("/api/v1/students/stu-1/notifications").status_code, 401)
        self.assertEqual(
            self.client.get("/api/v1/students/stu-1/notifications", headers=self.stu2_headers).status_code,
            403,
        )

        # Trigger sync via API
        sync_res = self.client.post(
            "/api/v1/students/stu-1/notifications/sync",
            json={"reference_date": "2026-12-15"},
            headers=self.stu1_headers,
        )
        self.assertEqual(sync_res.status_code, 200)
        self.assertEqual(sync_res.get_json()["created_count"], 2)

        # Internal service creates a system notification
        svc_res = self.client.post(
            "/api/v1/students/stu-1/notifications/sync",
            json={
                "notification_type": "system",
                "title": "Welcome",
                "message": "System ready",
                "dedup_key": "sys-welcome-1",
            },
            headers={"X-Internal-Service-Key": "test-internal-service-key"},
        )
        self.assertEqual(svc_res.status_code, 201)

        # List, read single, read all, preferences GET/PUT
        list_res = self.client.get(
            "/api/v1/students/stu-1/notifications?unread_only=true", headers=self.stu1_headers
        )
        self.assertEqual(list_res.status_code, 200)
        self.assertEqual(list_res.get_json()["unread_count"], 3)
        nid = list_res.get_json()["notifications"][0]["id"]

        self.assertEqual(
            self.client.patch(
                f"/api/v1/students/stu-1/notifications/{nid}/read", headers=self.stu1_headers
            ).status_code,
            200,
        )
        self.assertEqual(
            self.client.post(
                "/api/v1/students/stu-1/notifications/read-all", headers=self.stu1_headers
            ).get_json()["marked_read_count"],
            2,
        )

        put_pref = self.client.put(
            "/api/v1/students/stu-1/notification-preferences",
            json={"revision_reminders_enabled": False},
            headers=self.stu1_headers,
        )
        self.assertEqual(put_pref.status_code, 200)
        self.assertFalse(put_pref.get_json()["preferences"]["revision_reminders_enabled"])

        get_pref = self.client.get(
            "/api/v1/students/stu-1/notification-preferences", headers=self.stu1_headers
        )
        self.assertEqual(get_pref.status_code, 200)
        self.assertFalse(get_pref.get_json()["preferences"]["revision_reminders_enabled"])


if __name__ == "__main__":
    unittest.main()
