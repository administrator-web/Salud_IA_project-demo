import json

from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse


class ChatbotApiTests(TestCase):
    def setUp(self):
        self.client = Client()
        User = get_user_model()
        self.user = User.objects.create_user(username="tester", password="StrongPass123")

    def test_requires_authentication(self):
        response = self.client.post(
            "/chatbot/api/",
            data=json.dumps({"message": "Hola"}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 401)

    def test_authenticated_user_receives_reply(self):
        self.client.login(username="tester", password="StrongPass123")
        response = self.client.post(
            "/chatbot/api/",
            data=json.dumps({"message": "Hola"}),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("response", data)
        self.assertTrue(data["response"])  # El asistente responde con texto


class HealthPanelTests(TestCase):
    def setUp(self):
        self.client = Client()
        User = get_user_model()
        self.user = User.objects.create_user(username="paneluser", password="StrongPass123")

    def test_requires_login(self):
        response = self.client.get(reverse("health_panel"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("login", response.url)

    def test_authenticated_access(self):
        self.client.login(username="paneluser", password="StrongPass123")
        response = self.client.get(reverse("health_panel"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Panel de Salud Personal")
