from datetime import date

from django.contrib.auth.models import User
from django.db import models
from django.utils import timezone
from django.db.models.signals import post_save
from django.dispatch import receiver


TIPO_SANGRE_CHOICES = (
    ("A+", "A+"),
    ("A-", "A-"),
    ("B+", "B+"),
    ("B-", "B-"),
    ("AB+", "AB+"),
    ("AB-", "AB-"),
    ("O+", "O+"),
    ("O-", "O-"),
)

HABITO_FRECUENCIA_CHOICES = (
    ("nunca", "Nunca"),
    ("ocasional", "Ocasional"),
    ("frecuente", "Frecuente"),
)

ACTIVIDAD_FISICA_CHOICES = (
    ("sedentario", "Sedentario"),
    ("moderado", "Moderado"),
    ("activo", "Activo"),
)

GENERO_CHOICES = (
    ("M", "Masculino"),
    ("F", "Femenino"),
    ("O", "Otro"),
)

SILAIS_CHOICES = (
    ("Managua", "Managua"),
    ("Leon", "Leon"),
    ("Masaya", "Masaya"),
    ("Granada", "Granada"),
    ("Carazo", "Carazo"),
    ("Rivas", "Rivas"),
    ("Chinandega", "Chinandega"),
    ("Matagalpa", "Matagalpa"),
    ("Esteli", "Esteli"),
    ("Jinotega", "Jinotega"),
)

MUNICIPIOS_NICARAGUA = (
    ("Managua", "Managua (Managua)"),
    ("Tipitapa", "Tipitapa (Managua)"),
    ("Ciudad Sandino", "Ciudad Sandino (Managua)"),
    ("Leon", "Leon (Leon)"),
    ("Nagarote", "Nagarote (Leon)"),
    ("La Paz Centro", "La Paz Centro (Leon)"),
    ("Chinandega", "Chinandega (Chinandega)"),
    ("El Viejo", "El Viejo (Chinandega)"),
    ("Corinto", "Corinto (Chinandega)"),
    ("Masaya", "Masaya (Masaya)"),
    ("Nindiri", "Nindiri (Masaya)"),
    ("Nandasmo", "Nandasmo (Masaya)"),
    ("Granada", "Granada (Granada)"),
    ("Nandaime", "Nandaime (Granada)"),
    ("Diriomo", "Diriomo (Granada)"),
    ("Jinotepe", "Jinotepe (Carazo)"),
    ("Diriamba", "Diriamba (Carazo)"),
    ("San Marcos", "San Marcos (Carazo)"),
    ("Rivas", "Rivas (Rivas)"),
    ("San Juan del Sur", "San Juan del Sur (Rivas)"),
    ("Belen", "Belen (Rivas)"),
    ("Esteli", "Esteli (Esteli)"),
    ("Condega", "Condega (Esteli)"),
    ("La Trinidad", "La Trinidad (Esteli)"),
    ("Matagalpa", "Matagalpa (Matagalpa)"),
    ("Sébaco", "Sebaco (Matagalpa)"),
    ("Ciudad Dario", "Ciudad Dario (Matagalpa)"),
    ("Jinotega", "Jinotega (Jinotega)"),
    ("San Rafael del Norte", "San Rafael del Norte (Jinotega)"),
    ("Wiwili", "Wiwili (Jinotega)"),
    ("Boaco", "Boaco (Boaco)"),
    ("Camoapa", "Camoapa (Boaco)"),
    ("Teustepe", "Teustepe (Boaco)"),
    ("Juigalpa", "Juigalpa (Chontales)"),
    ("Santo Tomas", "Santo Tomas (Chontales)"),
    ("Acoyapa", "Acoyapa (Chontales)"),
    ("Bluefields", "Bluefields (RACCS)"),
    ("El Rama", "El Rama (RACCS)"),
    ("Nueva Guinea", "Nueva Guinea (RACCS)"),
)


class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    foto_perfil = models.ImageField(upload_to="profiles/", blank=True, null=True)
    cedula = models.CharField(max_length=20, blank=True, null=True, unique=True)
    departamento = models.CharField(max_length=120, blank=True, default="")
    municipio = models.CharField(max_length=120, choices=MUNICIPIOS_NICARAGUA, blank=True, null=True)
    procedencia = models.CharField(max_length=120, blank=True, default="")
    telefono = models.CharField(max_length=20, blank=True, null=True)
    fecha_nac = models.DateField(blank=True, null=True)
    genero = models.CharField(
        max_length=1,
        choices=GENERO_CHOICES,
        blank=True,
        null=True,
    )
    direccion = models.CharField(max_length=255, blank=True, null=True, verbose_name="Dirección Exacta (Domicilio)")
    peso = models.DecimalField(max_digits=5, decimal_places=2, blank=True, null=True)
    altura = models.DecimalField(max_digits=4, decimal_places=1, blank=True, null=True)
    condiciones = models.TextField(blank=True, null=True)

    # Datos de emergencia
    tipo_sangre = models.CharField(max_length=3, choices=TIPO_SANGRE_CHOICES, blank=True, null=True)
    contacto_emergencia_nombre = models.CharField(max_length=120, blank=True, null=True)
    contacto_emergencia_telefono = models.CharField(max_length=20, blank=True, null=True)

    # Historial medico estructurado
    enfermedades_cronicas = models.TextField(
        blank=True,
        null=True,
        help_text="Ej. Hipertension, Diabetes. Separadas por comas",
    )
    alergias = models.TextField(
        blank=True,
        null=True,
        help_text="Medicamentos o alimentos",
    )
    medicacion_actual = models.TextField(blank=True, null=True)

    # Estilo de vida (prevencion)
    habito_tabaquismo = models.CharField(
        max_length=10,
        choices=HABITO_FRECUENCIA_CHOICES,
        blank=True,
        null=True,
    )
    habito_alcohol = models.CharField(
        max_length=10,
        choices=HABITO_FRECUENCIA_CHOICES,
        blank=True,
        null=True,
    )
    actividad_fisica = models.CharField(
        max_length=12,
        choices=ACTIVIDAD_FISICA_CHOICES,
        blank=True,
        null=True,
    )

    # Datos institucionales (Nicaragua)
    silais = models.CharField(max_length=100, choices=SILAIS_CHOICES, blank=True, null=True)

    fecha_registro = models.DateTimeField(auto_now_add=True)

    @property
    def edad(self):
        if self.fecha_nac:
            today = date.today()
            return (
                today.year - self.fecha_nac.year
                - ((today.month, today.day) < (self.fecha_nac.month, self.fecha_nac.day))
            )
        return None

    def __str__(self):
        return f"{self.user.username} - {self.edad} años"

class ConsultaChatbot(models.Model):
    usuario = models.ForeignKey(User, on_delete=models.CASCADE)
    mensaje = models.TextField()
    respuesta = models.TextField()
    preclasificacion = models.CharField(max_length=100)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Consulta de {self.usuario.username} - {self.fecha_creacion}"


class ChatConversation(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="chat_conversations")
    title = models.CharField(max_length=150, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)
    last_intent = models.CharField(max_length=120, blank=True)
    pending_goal = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["-updated_at"]

    def __str__(self) -> str:  # pragma: no cover - representación legible
        return f"Conversación de {self.user.username} ({'activa' if self.is_active else 'cerrada'})"


class ChatMessage(models.Model):
    ROLE_CHOICES = (
        ("user", "Usuario"),
        ("assistant", "Asistente"),
        ("system", "Sistema"),
    )

    conversation = models.ForeignKey(ChatConversation, on_delete=models.CASCADE, related_name="messages")
    role = models.CharField(max_length=15, choices=ROLE_CHOICES)
    content = models.TextField()
    metadata = models.JSONField(default=dict, blank=True)
    intent = models.CharField(max_length=120, blank=True)
    pending_goal = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self) -> str:  # pragma: no cover - representación legible
        return f"{self.role} ({self.created_at:%Y-%m-%d %H:%M})"


class UserMetricSnapshot(models.Model):
    SOURCE_CHAT = "chat"
    SOURCE_SELF_REPORT = "self_report"
    SOURCE_CHOICES = (
        (SOURCE_CHAT, "Chatbot"),
        (SOURCE_SELF_REPORT, "Autoinforme"),
    )

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="metric_snapshots")
    captured_at = models.DateField(default=timezone.now)
    bmi = models.DecimalField(max_digits=5, decimal_places=2, blank=True, null=True)
    hydration_liters = models.DecimalField(max_digits=4, decimal_places=2, blank=True, null=True)
    sleep_hours = models.DecimalField(max_digits=4, decimal_places=2, blank=True, null=True)
    source = models.CharField(max_length=20, choices=SOURCE_CHOICES, default=SOURCE_CHAT)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-captured_at", "-created_at"]
        indexes = [
            models.Index(fields=["user", "captured_at"]),
        ]

    def __str__(self) -> str:  # pragma: no cover - lectura amigable
        return f"Snapshot {self.user.username} {self.captured_at}"


class MoodEntry(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="mood_entries")
    value = models.PositiveSmallIntegerField()
    note = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:  # pragma: no cover - lectura amigable
        return f"Estado de ánimo {self.user.username}: {self.value}"


class BadgeType(models.Model):
    slug = models.SlugField(unique=True)
    name = models.CharField(max_length=80)
    description = models.CharField(max_length=255)
    criteria = models.JSONField(default=dict, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:  # pragma: no cover - lectura amigable
        return self.name


class UserBadge(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="earned_badges")
    badge = models.ForeignKey(BadgeType, on_delete=models.CASCADE, related_name="awarded_to")
    earned_at = models.DateTimeField(auto_now_add=True)
    notes = models.CharField(max_length=255, blank=True)

    class Meta:
        unique_together = ("user", "badge")
        ordering = ["-earned_at"]

    def __str__(self) -> str:  # pragma: no cover - lectura amigable
        return f"{self.user.username} - {self.badge.name}"


def lab_report_upload_path(instance, filename):
    timestamp = timezone.now().strftime("%Y%m%d")
    return f"lab_reports/{instance.user_id}/{timestamp}_{filename}"


class LabReport(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="lab_reports")
    file = models.FileField(upload_to=lab_report_upload_path)
    description = models.CharField(max_length=255, blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    ai_context = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["-uploaded_at"]

    def __str__(self) -> str:  # pragma: no cover - lectura amigable
        return f"LabReport {self.user.username} {self.file.name}"


class PublicFairCard(models.Model):
    BADGE_SPECIALIZED = "Specialized Attention"
    BADGE_NO_CLINICS = "No Clinics"
    BADGE_CHOICES = (
        (BADGE_SPECIALIZED, "Specialized Attention"),
        (BADGE_NO_CLINICS, "No Clinics"),
    )

    month = models.CharField(max_length=40)
    date_label = models.CharField(max_length=40)
    title = models.CharField(max_length=120)
    image = models.ImageField(upload_to="fair_banners/", blank=True, null=True)
    detail = models.CharField(max_length=255)
    location = models.CharField(max_length=120)
    badge = models.CharField(max_length=30, choices=BADGE_CHOICES)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name="published_fair_cards")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:  # pragma: no cover - lectura amigable
        return f"{self.month} {self.date_label} - {self.title}"

# Señal: crea un perfil vacío al crear un usuario
@receiver(post_save, sender=User)
def guardar_perfil_usuario(sender, instance, created, **kwargs):
    if created:
        UserProfile.objects.create(user=instance)
    else:
        # solo guarda si el perfil ya existe
        instance.userprofile.save()
