# Salud IA – Asistente Virtual para la Salud

## 🏥 Temática
Salud

## 🎯 Objetivo
Plataforma web que permite interactuar con un asistente virtual para brindar información sobre cuidado de la salud, hábitos, rutinas de ejercicio, vacunación, signos de alerta y unidades de salud cercanas.

## 💡 Funcionalidades
- Preclasificación de enfermedades.
- Promoción de campañas e información de salud.
- Calendario de ferias y jornadas de salud.
- Programación de clínicas móviles.
- Visualización de unidades de salud cercanas.
- Chatbot inteligente para consultas interactivas.

## 🌐 Páginas principales
1. **Inicio** – Bienvenida y resumen de servicios.
2. **Campañas** – Cards con campañas activas y enlaces oficiales.
3. **Ferias de Salud** – Calendario de eventos con fechas, municipios y lugares.
4. **Contacto / Registro** – Formulario para crear cuenta y recibir recomendaciones personalizadas.

## ⚙️ Instalación rápida
# Clonar repositorio
```bash
git clone https://github.com/tu-usuario/salud-ia.git
cd salud-ia
```

# Crear y activar entorno virtual
```bash
python -m venv venv
```

# Windows (PowerShell)
```powershell
.\venv\Scripts\Activate.ps1
```

# Windows (CMD)
```bat
venv\Scripts\activate.bat
```
# Linux/macOS
```bash
source venv/bin/activate
```

# Instalar dependencias de Python
```bash
pip install -r requirements.txt
```

# Instalar dependencias de Node.js (Tailwind)
```bash
npm install
```

# Migrar base de datos SQLite3 de Django
```bash
python manage.py migrate
```

# Ejecutar servidor
```bash
python manage.py runserver
```

Abrir en el navegador: http://127.0.0.1:8000

### Configurar Groq (opcional para el chatbot IA)
1. Crea una cuenta en [console.groq.com](https://console.groq.com/) y genera una API Key.
2. Copia el archivo `.env.example` a `.env` y coloca tu clave (Windows PowerShell):

```powershell
Copy-Item .env.example .env
(Get-Content .env) -replace '^GROQ_API_KEY=.*','GROQ_API_KEY=tu_api_key' | Set-Content .env
```

3. Alternativa: exportarla solo para la sesión actual (PowerShell):

```powershell
$env:GROQ_API_KEY = "tu_api_key"
```

4. Reinicia `python manage.py runserver` para que el backend lea la variable y use el modelo `llama-3.1-8b-instant`.



## 📂 Estructura del proyecto
```
salud-ia/
├─ saludapp/           # Modelos, vistas, forms y admin
├─ templates/          # Layout y páginas: home, campañas, ferias, contacto
├─ static/             # CSS, JS, imágenes
├─ db.sqlite3          # Base de datos SQLite3
├─ manage.py
├─ package.json
├─ README.md
└─ .gitignore
```


## 🧰 Tecnologías Utilizadas

### Backend: Python, Django
### Frontend: HTML, Tailwind CSS, JS
### DB: db.sqlite3
### Compilación CSS: Node.js, Tailwind

<p align="center">
  <a href="https://skillicons.dev">
    <img src="https://skillicons.dev/icons?i=python,django,html,css,js,tailwind,sqlite,&perline=14" />
  </a>
</p>

## Recursos
### Django Docs
### Tailwind CSS
### MINSA Nicaragua
