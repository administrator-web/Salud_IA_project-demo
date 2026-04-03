from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase

from saludapp.models import ChatConversation, ChatMessage
from saludapp.services.health_metrics import parse_metrics_from_text, record_user_message_metrics


class ParseMetricsTests(TestCase):
    def test_extracts_hydration_sleep_and_bmi(self):
        text = "Hoy bebí 2.5 litros de agua, dormí 7 horas y mi IMC es 23.4"
        metrics = parse_metrics_from_text(text)
        self.assertEqual(metrics["hydration_liters"], Decimal("2.5"))
        self.assertEqual(metrics["sleep_hours"], Decimal("7"))
        self.assertEqual(metrics["bmi"], Decimal("23.4"))

    def test_returns_empty_for_irrelevant_text(self):
        metrics = parse_metrics_from_text("Hoy fui al parque")
        self.assertEqual(metrics, {})


class RecordUserMessageMetricsTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.user = User.objects.create_user(username="metric_tester")
        self.conversation = ChatConversation.objects.create(user=self.user)

    def test_creates_snapshot_when_text_contains_metrics(self):
        message = ChatMessage.objects.create(
            conversation=self.conversation,
            role="user",
            content="Tomé 2 litros de agua y dormí 8 horas",
        )
        record_user_message_metrics(message)
        snapshot = self.user.metric_snapshots.first()
        self.assertIsNotNone(snapshot)
        self.assertEqual(snapshot.hydration_liters, Decimal("2"))
        self.assertEqual(snapshot.sleep_hours, Decimal("8"))

    def test_no_snapshot_when_no_metrics(self):
        message = ChatMessage.objects.create(
            conversation=self.conversation,
            role="user",
            content="Solo quería saludar",
        )
        record_user_message_metrics(message)
        self.assertFalse(self.user.metric_snapshots.exists())
