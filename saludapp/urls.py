from django.urls import path

from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('campañas/', views.campañas, name='campañas'),
    path('campanas/', views.campanas, name='campanas'),
    path('chatbot/', views.chatbot, name='chatbot'),
    path('chat/', views.chat, name='chat'),
    path('chatbot/api/', views.chatbot_api, name='chatbot_api'),
    path('contacto/', views.contacto, name='contacto'),
    path('ferias/', views.ferias, name='ferias'),
    path('mapa/', views.mapa, name='mapa'),
    path('register/', views.register, name='register'),
    path('galeria/', views.galeria, name='galeria'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('panel/', views.health_panel, name='health_panel'),
    path('perfil/', views.perfil, name='perfil'),
]