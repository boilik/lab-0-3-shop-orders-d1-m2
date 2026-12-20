from django.contrib.auth.views import LoginView, LogoutView
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path
from store import views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", views.catalog, name="catalog"),
    path("books/<int:pk>/", views.detail, name="book"),
    path("login/", LoginView.as_view(next_page="/"), name="login"),
    path("logout/", LogoutView.as_view(next_page="/"), name="logout"),
    path("signup/", views.signup, name="signup"),
    path("basket/", views.basket, name="basket"),
    path("basket/<int:pk>/", views.update, name="update"),
    path("basket/code/", views.apply_code, name="apply_code"),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
