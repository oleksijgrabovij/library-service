from rest_framework import viewsets
from rest_framework.exceptions import ValidationError

from books.models import Book

from books.serializers import BookSerializer
from books.permissions import IsAdminOrReadOnly

from django.db.models.deletion import ProtectedError


class BookViewSet(viewsets.ModelViewSet):
    queryset = Book.objects.all()
    serializer_class = BookSerializer
    permission_classes = [IsAdminOrReadOnly]

    def perform_destroy(self, instance):
        try:
            instance.delete()
        except ProtectedError as error:
            raise ValidationError({
                "detail": "Cannot delete a book with borrowing history."
            }) from error
