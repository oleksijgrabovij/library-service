from django.utils import timezone

from rest_framework import serializers
from borrowings.models import Borrowing


class BorrowingSerializer(serializers.ModelSerializer):
    class Meta:
        model = Borrowing
        fields = (
            "id",
            "borrow_date",
            "expected_return_date",
            "actual_return_date",
            "book",
            "user"
        )
        read_only_fields = (
            "id",
            "borrow_date",
            "actual_return_date",
            "user"
        )

    def validate_expected_return_date(self, expected_return_date):
        if expected_return_date <= timezone.localdate():
            raise serializers.ValidationError(
                "Expected return date must be in the future."
            )
        return expected_return_date
