from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("books.urls")),
    path("api/", include("borrowings.urls")),
    path("api/users/", include("users.urls")),
]
