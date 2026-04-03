import json

from django.contrib.auth import get_user_model
from django.test import Client

User = get_user_model()
user, _ = User.objects.get_or_create(username="apitester")
user.set_password("StrongPass123!")
user.save()

client = Client()
logged = client.login(username="apitester", password="StrongPass123!")
print("login", logged)

response = client.post(
    "/chatbot/api/",
    data=json.dumps({"message": "Hola, necesito ayuda de salud"}),
    content_type="application/json",
    HTTP_HOST="localhost",
)

print("status", response.status_code)
print("body", response.content.decode("utf-8"))
