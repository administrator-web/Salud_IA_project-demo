from django import forms
from django.contrib.auth.models import User
from .models import (
    LabReport,
    MoodEntry,
    UserMetricSnapshot,
    UserProfile,
)

class UserRegistrationForm(forms.ModelForm):
    password = forms.CharField(widget=forms.PasswordInput(attrs={
        "class": "auth-input"
    }))
    password2 = forms.CharField(label="Repite la contraseña", widget=forms.PasswordInput(attrs={
        "class": "auth-input"
    }))

    class Meta:
        model = User
        fields = ("username", "email", "first_name", "last_name", "password")
        widgets = {
            'username': forms.TextInput(attrs={"class": "auth-input"}),
            'email': forms.EmailInput(attrs={"class": "auth-input"}),
            'first_name': forms.TextInput(attrs={"class": "auth-input"}),
            'last_name': forms.TextInput(attrs={"class": "auth-input"}),
        }

    def clean_password2(self):
        cd = self.cleaned_data
        if cd["password"] != cd["password2"]:
            raise forms.ValidationError("Las contraseñas no coinciden.")
        return cd["password2"]


class UserForm(forms.ModelForm):
    password = forms.CharField(
        required=False,
        widget=forms.PasswordInput(attrs={"class": "auth-input"}),
    )
    password2 = forms.CharField(
        required=False,
        label="Repite la contraseña",
        widget=forms.PasswordInput(attrs={"class": "auth-input"}),
    )

    class Meta:
        model = User
        fields = ["username", "first_name", "last_name", "email", "password"]
        widgets = {
            "username": forms.TextInput(attrs={"class": "auth-input"}),
            "first_name": forms.TextInput(attrs={"class": "auth-input"}),
            "last_name": forms.TextInput(attrs={"class": "auth-input"}),
            "email": forms.EmailInput(attrs={"class": "auth-input"}),
            "password": forms.PasswordInput(attrs={"class": "auth-input"}),
        }

    def __init__(self, *args, require_password: bool = False, **kwargs):
        super().__init__(*args, **kwargs)
        self.require_password = require_password
        if require_password:
            self.fields["password"].required = True
            self.fields["password2"].required = True

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        password2 = cleaned_data.get("password2")

        if self.require_password and not password:
            self.add_error("password", "Este campo es obligatorio.")

        if password or password2:
            if password != password2:
                self.add_error("password2", "Las contraseñas no coinciden.")

        return cleaned_data

    def save(self, commit=True):
        user = super().save(commit=False)
        password = self.cleaned_data.get("password")
        if password:
            user.set_password(password)
        if commit:
            user.save()
        return user

class UserProfileForm(forms.ModelForm):
    class Meta:
        model = UserProfile
        fields = ('telefono', 'fecha_nac', 'genero', 'direccion', 'peso', 'altura', 'condiciones')
        widgets = {
            'telefono': forms.TextInput(attrs={'class': 'auth-input'}),
            'fecha_nac': forms.DateInput(attrs={'type': 'date', 'class': 'auth-input'}),
            'genero': forms.Select(attrs={'class': 'auth-input'}, 
                                  choices=[('', 'Selecciona...'), ('M', 'Masculino'), ('F', 'Femenino')]),
            'direccion': forms.TextInput(attrs={'class': 'auth-input'}),
            'peso': forms.NumberInput(attrs={'class': 'auth-input', 'step': '0.1'}),
            'altura': forms.NumberInput(attrs={'class': 'auth-input', 'step': '0.1'}),
            'condiciones': forms.Textarea(attrs={'class': 'auth-input', 'rows': 3}),
        }


class ProfileForm(forms.ModelForm):
    fecha_nac = forms.DateField(
        required=False,
        input_formats=["%Y-%m-%d"],
        widget=forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
    )

    class Meta:
        model = UserProfile
        fields = [
            "foto_perfil",
            "cedula",
            "telefono",
            "genero",
            "fecha_nac",
            "municipio",
            "silais",
            "tipo_sangre",
            "direccion",
            "peso",
            "altura",
            "condiciones",
        ]
        widgets = {
            "foto_perfil": forms.ClearableFileInput(attrs={"class": "hidden", "accept": "image/*"}),
            "cedula": forms.TextInput(attrs={"class": "auth-input"}),
            "telefono": forms.TextInput(attrs={"class": "auth-input"}),
            "genero": forms.Select(attrs={"class": "w-full rounded-xl border border-slate-200 bg-white px-4 py-2.5 shadow-sm"}),
            "direccion": forms.TextInput(attrs={"class": "auth-input"}),
            "municipio": forms.Select(attrs={"class": "w-full rounded-xl border border-slate-200 bg-white px-4 py-2.5 shadow-sm"}),
            "silais": forms.Select(attrs={"class": "rounded-xl border border-slate-200 bg-white px-4 py-2.5 shadow-sm"}),
            "tipo_sangre": forms.Select(attrs={"class": "rounded-xl border border-slate-200 bg-white px-4 py-2.5 shadow-sm"}),
            "peso": forms.NumberInput(attrs={"class": "auth-input", "step": "0.1"}),
            "altura": forms.NumberInput(attrs={"class": "auth-input", "step": "0.1"}),
            "condiciones": forms.Textarea(attrs={"class": "auth-input", "rows": 3}),
        }


# Alias de compatibilidad para vistas/plantillas existentes.
UserRegistrationForm = UserForm
UserProfileForm = ProfileForm
RegistroForm = UserForm


class HealthCheckForm(forms.ModelForm):
    class Meta:
        model = UserMetricSnapshot
        fields = ("captured_at", "hydration_liters", "sleep_hours", "bmi")
        labels = {
            "captured_at": "Fecha del registro",
            "hydration_liters": "Agua ingerida (L)",
            "sleep_hours": "Sueño (horas)",
            "bmi": "IMC",
        }
        widgets = {
            "captured_at": forms.DateInput(attrs={
                "type": "date",
                "class": "w-full rounded-xl border border-gray-200 bg-white px-4 py-2 focus:border-[#00A884] focus:ring-2 focus:ring-[#00A884]/20",
            }),
            "hydration_liters": forms.NumberInput(attrs={
                "class": "w-full rounded-xl border border-gray-200 bg-white px-4 py-2 focus:border-[#00A884] focus:ring-2 focus:ring-[#00A884]/20",
                "step": "0.1",
                "min": "0",
            }),
            "sleep_hours": forms.NumberInput(attrs={
                "class": "w-full rounded-xl border border-gray-200 bg-white px-4 py-2 focus:border-[#00A884] focus:ring-2 focus:ring-[#00A884]/20",
                "step": "0.1",
                "min": "0",
            }),
            "bmi": forms.NumberInput(attrs={
                "class": "w-full rounded-xl border border-gray-200 bg-white px-4 py-2 focus:border-[#00A884] focus:ring-2 focus:ring-[#00A884]/20",
                "step": "0.1",
                "min": "0",
            }),
        }


class MoodEntryForm(forms.ModelForm):
    value = forms.IntegerField(
        min_value=1,
        max_value=5,
        widget=forms.NumberInput(
            attrs={
                "type": "range",
                "min": "1",
                "max": "5",
                "class": "w-full",
            }
        ),
    )

    class Meta:
        model = MoodEntry
        fields = ("value", "note")
        labels = {
            "value": "Nivel de ánimo",
            "note": "Notas opcionales",
        }
        widgets = {
            "note": forms.Textarea(
                attrs={
                    "rows": 2,
                    "class": "w-full rounded-xl border border-gray-200 bg-white px-4 py-2 focus:border-indigo-500 focus:ring-2 focus:ring-indigo-200",
                }
            ),
        }


class LabReportUploadForm(forms.ModelForm):
    class Meta:
        model = LabReport
        fields = ("file", "description")
        labels = {
            "file": "Archivo del laboratorio",
            "description": "Descripción",
        }
        widgets = {
            "file": forms.ClearableFileInput(
                attrs={
                    "class": "w-full rounded-xl border border-dashed border-gray-300 bg-white px-4 py-3 focus:border-blue-500 focus:ring-2 focus:ring-blue-200",
                }
            ),
            "description": forms.Textarea(
                attrs={
                    "rows": 2,
                    "class": "w-full rounded-xl border border-gray-200 bg-white px-4 py-2 focus:border-blue-500 focus:ring-2 focus:ring-blue-200",
                    "placeholder": "Describe brevemente el estudio",
                }
            ),
        }

    def clean_file(self):
        file = self.cleaned_data["file"]
        if file.size > 5 * 1024 * 1024:
            raise forms.ValidationError("El archivo supera el límite de 5 MB.")
        allowed = {"application/pdf", "image/jpeg", "image/png"}
        if file.content_type not in allowed:
            raise forms.ValidationError("Formato no permitido. Usa PDF, JPG o PNG.")
        return file