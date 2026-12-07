from django.urls import path

from .views import DetailView, GenerateView, HomeView, QrImageView

app_name = "analyses"

urlpatterns = [
    path("", HomeView.as_view(), name="home"),
    path("generate/<str:analysis_type>/", GenerateView.as_view(), name="generate"),
    path("analyses/<uuid:public_id>/", DetailView.as_view(), name="detail"),
    path("analyses/<uuid:public_id>/qr.png", QrImageView.as_view(), name="qr_image"),
]
