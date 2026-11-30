from django.urls import path

from . import views

app_name = "solicitacoes"

urlpatterns = [
    path("", views.lista, name="lista"),
    path("nova/", views.nova, name="nova"),
    path("<int:pk>/", views.detalhe, name="detalhe"),
    path("<int:pk>/atualizar/", views.atualizar, name="atualizar"),
]
