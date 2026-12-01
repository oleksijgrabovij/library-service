from django.db import transaction
from django.db.models import F
from django.utils import timezone

from rest_framework import mixins, serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from books.models import Book
from borrowings.models import Borrowing
from borrowings.serializers import BorrowingSerializer


class BorrowingViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    viewsets.GenericViewSet,
):
    queryset = Borrowing.objects.all()
    serializer_class = BorrowingSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = super().get_queryset()

        if not self.request.user.is_staff:
            queryset = queryset.filter(user=self.request.user)
        else:
            user_id = self.request.query_params.get("user_id")

            if user_id:
                if not user_id.isdigit():
                    raise serializers.ValidationError(
                        {"user_id": "User ID must be a positive integer."}
                    )

                queryset = queryset.filter(user_id=user_id)

        is_active = self.request.query_params.get("is_active")

        if is_active is not None:
            is_active = is_active.strip().lower()

            if is_active == "true":
                queryset = queryset.filter(
                    actual_return_date__isnull=True
                )
            elif is_active == "false":
                queryset = queryset.filter(
                    actual_return_date__isnull=False
                )
            else:
                raise ValidationError({
                    "is_active": "Must be 'true' or 'false'."
                })

        return queryset

    @transaction.atomic
    def perform_create(self, serializer):
        book = serializer.validated_data["book"]

        updated = Book.objects.filter(
            pk=book.pk,
            inventory__gt=0,
        ).update(inventory=F("inventory") - 1)

        if not updated:
            raise serializers.ValidationError(
                {"book": "This book is not available."}
            )

        serializer.save(user=self.request.user)

    @action(detail=True, methods=["post"], url_path="return")
    @transaction.atomic
    def return_book(self, request, pk=None):
        borrowing = self.get_object()

        updated = Borrowing.objects.filter(
            pk=borrowing.pk,
            actual_return_date__isnull=True,
        ).update(actual_return_date=timezone.localdate())

        if not updated:
            raise serializers.ValidationError(
                {"detail": "This book has already been returned."}
            )

        Book.objects.filter(
            pk=borrowing.book_id
        ).update(inventory=F("inventory") + 1)

        borrowing.refresh_from_db()

        return Response(
            self.get_serializer(borrowing).data,
            status=status.HTTP_200_OK,
        )
