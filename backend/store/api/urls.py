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
from .orders import History, OwnOrder, Cancel, Queue, Inspect, Move
from .promos import Check, Offers, Disable

urlpatterns += [
    path("orders/", History.as_view()),
    path("orders/<int:pk>/", OwnOrder.as_view()),
    path("orders/<int:pk>/cancel/", Cancel.as_view()),
    path("staff/orders/", Queue.as_view()),
    path("staff/orders/<int:pk>/", Inspect.as_view()),
    path("staff/orders/<int:pk>/status/", Move.as_view()),
    path("promo/check/", Check.as_view()),
    path("staff/promos/", Offers.as_view()),
    path("staff/promos/<int:pk>/disable/", Disable.as_view()),
]
