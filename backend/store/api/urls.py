from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from .accounts import Register, Me

urlpatterns = [
    path("auth/register/", Register.as_view()),
    path("auth/me/", Me.as_view()),
    path("auth/token/", TokenObtainPairView.as_view()),
    path("auth/token/refresh/", TokenRefreshView.as_view()),
]
from .catalog import Options, Catalog, Details, StaffCatalog, EditBook

urlpatterns += [
    path("options/", Options.as_view()),
    path("books/", Catalog.as_view()),
    path("books/<int:pk>/", Details.as_view()),
    path("staff/books/", StaffCatalog.as_view()),
    path("staff/books/<int:pk>/", EditBook.as_view()),
]
