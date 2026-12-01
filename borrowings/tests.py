
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone

from rest_framework import status
from rest_framework.test import APITestCase

from books.models import Book
from borrowings.models import Borrowing


class BorrowingAPITests(APITestCase):
    def setUp(self):
        user_model = get_user_model()

        self.user = user_model.objects.create_user(
            email="reader@example.com",
            password="TestPass123!",
        )

        self.other_user = user_model.objects.create_user(
            email="other@example.com",
            password="TestPass123!",
        )

        self.admin = user_model.objects.create_superuser(
            email="admin@example.com",
            password="TestPass123!",
        )

        self.book = Book.objects.create(
            title="Harry Potter",
            author="J. K. Rowling",
            cover="HARD",
            inventory=3,
            daily_fee=Decimal("2.50"),
        )

        self.empty_book = Book.objects.create(
            title="Unavailable Book",
            author="Test Author",
            cover="SOFT",
            inventory=0,
            daily_fee=Decimal("1.00"),
        )

        self.future_date = timezone.localdate() + timedelta(days=7)
        self.list_url = reverse("borrowing-list")

    def create_borrowing(
        self,
        user=None,
        book=None,
        returned=False,
    ):
        return Borrowing.objects.create(
            user=user or self.user,
            book=book or self.book,
            expected_return_date=self.future_date,
            actual_return_date=(
                timezone.localdate() if returned else None
            ),
        )

    def test_anonymous_user_cannot_list_borrowings(self):
        response = self.client.get(self.list_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_user_sees_only_own_borrowings(self):
        own_borrowing = self.create_borrowing()
        self.create_borrowing(user=self.other_user)

        self.client.force_authenticate(user=self.user)

        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 1)
        self.assertEqual(
            response.data["results"][0]["id"],
            own_borrowing.id,
        )

    def test_admin_can_see_all_borrowings(self):
        self.create_borrowing(user=self.user)
        self.create_borrowing(user=self.other_user)

        self.client.force_authenticate(user=self.admin)

        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 2)

    def test_admin_can_filter_by_user_id(self):
        own_borrowing = self.create_borrowing(user=self.user)
        self.create_borrowing(user=self.other_user)

        self.client.force_authenticate(user=self.admin)

        response = self.client.get(
            self.list_url,
            {"user_id": self.user.id},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 1)
        self.assertEqual(
            response.data["results"][0]["id"],
            own_borrowing.id,
        )

    def test_regular_user_cannot_filter_other_users(self):
        self.create_borrowing(user=self.user)
        self.create_borrowing(user=self.other_user)

        self.client.force_authenticate(user=self.user)

        response = self.client.get(
            self.list_url,
            {"user_id": self.other_user.id},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 1)
        self.assertEqual(
            response.data["results"][0]["user"],
            self.user.id,
        )

    def test_filter_active_borrowings(self):
        active = self.create_borrowing()
        self.create_borrowing(returned=True)

        self.client.force_authenticate(user=self.user)

        response = self.client.get(
            self.list_url,
            {"is_active": "true"},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 1)
        self.assertEqual(response.data["results"][0]["id"], active.id)

    def test_filter_returned_borrowings(self):
        self.create_borrowing()
        returned = self.create_borrowing(returned=True)

        self.client.force_authenticate(user=self.user)

        response = self.client.get(
            self.list_url,
            {"is_active": "false"},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 1)
        self.assertEqual(response.data["results"][0]["id"], returned.id)

    def test_list_without_filter_returns_all_own_borrowings(self):
        self.create_borrowing()
        self.create_borrowing(returned=True)

        self.client.force_authenticate(user=self.user)

        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 2)

    def test_user_can_retrieve_own_borrowing(self):
        borrowing = self.create_borrowing()

        self.client.force_authenticate(user=self.user)

        url = reverse("borrowing-detail", args=[borrowing.id])
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["id"], borrowing.id)

    def test_user_cannot_retrieve_other_users_borrowing(self):
        borrowing = self.create_borrowing(user=self.other_user)

        self.client.force_authenticate(user=self.user)

        url = reverse("borrowing-detail", args=[borrowing.id])
        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_user_can_create_borrowing(self):
        self.client.force_authenticate(user=self.user)

        payload = {
            "book": self.book.id,
            "expected_return_date": self.future_date.isoformat(),
        }

        response = self.client.post(
            self.list_url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        borrowing = Borrowing.objects.get(
            id=response.data["id"]
        )

        self.assertEqual(borrowing.user, self.user)
        self.assertEqual(borrowing.book, self.book)
        self.assertIsNone(borrowing.actual_return_date)

        self.book.refresh_from_db()
        self.assertEqual(self.book.inventory, 2)

    def test_user_cannot_borrow_unavailable_book(self):
        self.client.force_authenticate(user=self.user)

        payload = {
            "book": self.empty_book.id,
            "expected_return_date": self.future_date.isoformat(),
        }

        response = self.client.post(
            self.list_url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertEqual(Borrowing.objects.count(), 0)

        self.empty_book.refresh_from_db()
        self.assertEqual(self.empty_book.inventory, 0)

    def test_cannot_borrow_with_past_return_date(self):
        self.client.force_authenticate(user=self.user)

        yesterday = timezone.localdate() - timedelta(days=1)

        payload = {
            "book": self.book.id,
            "expected_return_date": yesterday.isoformat(),
        }

        response = self.client.post(
            self.list_url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.book.refresh_from_db()
        self.assertEqual(self.book.inventory, 3)

    def test_cannot_borrow_with_today_as_return_date(self):
        self.client.force_authenticate(user=self.user)

        payload = {
            "book": self.book.id,
            "expected_return_date": timezone.localdate().isoformat(),
        }

        response = self.client.post(
            self.list_url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_user_cannot_assign_borrowing_to_another_user(self):
        self.client.force_authenticate(user=self.user)

        payload = {
            "book": self.book.id,
            "expected_return_date": self.future_date.isoformat(),
            "user": self.other_user.id,
        }

        response = self.client.post(
            self.list_url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        borrowing = Borrowing.objects.get(
            id=response.data["id"]
        )

        self.assertEqual(borrowing.user, self.user)

    def test_return_book_increases_inventory(self):
        borrowing = self.create_borrowing()

        self.client.force_authenticate(user=self.user)

        url = reverse(
            "borrowing-return-book",
            args=[borrowing.id],
        )

        response = self.client.post(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        borrowing.refresh_from_db()
        self.book.refresh_from_db()

        self.assertEqual(
            borrowing.actual_return_date,
            timezone.localdate(),
        )
        self.assertEqual(self.book.inventory, 4)

    def test_cannot_return_book_twice(self):
        borrowing = self.create_borrowing()

        self.client.force_authenticate(user=self.user)

        url = reverse(
            "borrowing-return-book",
            args=[borrowing.id],
        )

        first_response = self.client.post(url)
        second_response = self.client.post(url)

        self.assertEqual(
            first_response.status_code,
            status.HTTP_200_OK,
        )
        self.assertEqual(
            second_response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.book.refresh_from_db()
        self.assertEqual(self.book.inventory, 4)

    def test_user_cannot_return_another_users_book(self):
        borrowing = self.create_borrowing(user=self.other_user)

        self.client.force_authenticate(user=self.user)

        url = reverse(
            "borrowing-return-book",
            args=[borrowing.id],
        )

        response = self.client.post(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

        borrowing.refresh_from_db()
        self.assertIsNone(borrowing.actual_return_date)

    def test_admin_cannot_filter_invalid_user_id(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.get(
            self.list_url,
            {"user_id": "abc"},
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )
