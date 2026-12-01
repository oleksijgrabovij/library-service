
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.urls import reverse

from rest_framework import status
from rest_framework.test import APITestCase

from books.models import Book


class BookAPITests(APITestCase):
    def setUp(self):
        user_model = get_user_model()

        self.user = user_model.objects.create_user(
            email="reader@example.com",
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
            inventory=10,
            daily_fee=Decimal("2.50"),
        )

        self.list_url = reverse("book-list")
        self.detail_url = reverse(
            "book-detail",
            args=[self.book.id],
        )

    def test_anonymous_user_can_list_books(self):
        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 1)

    def test_anonymous_user_can_retrieve_book(self):
        response = self.client.get(self.detail_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["title"], "Harry Potter")

    def test_regular_user_cannot_create_book(self):
        self.client.force_authenticate(user=self.user)

        payload = {
            "title": "The Hobbit",
            "author": "J. R. R. Tolkien",
            "cover": "SOFT",
            "inventory": 5,
            "daily_fee": "1.50",
        }

        response = self.client.post(
            self.list_url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(Book.objects.count(), 1)

    def test_admin_can_create_book(self):
        self.client.force_authenticate(user=self.admin)

        payload = {
            "title": "The Hobbit",
            "author": "J. R. R. Tolkien",
            "cover": "SOFT",
            "inventory": 5,
            "daily_fee": "1.50",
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
        self.assertEqual(Book.objects.count(), 2)

    def test_admin_can_update_book(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.patch(
            self.detail_url,
            {"inventory": 8},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.book.refresh_from_db()
        self.assertEqual(self.book.inventory, 8)

    def test_regular_user_cannot_update_book(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.patch(
            self.detail_url,
            {"inventory": 8},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

        self.book.refresh_from_db()
        self.assertEqual(self.book.inventory, 10)

    def test_admin_can_delete_book(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.delete(self.detail_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT,
        )
        self.assertFalse(
            Book.objects.filter(id=self.book.id).exists()
        )

    def test_regular_user_cannot_delete_book(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.delete(self.detail_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertTrue(
            Book.objects.filter(id=self.book.id).exists()
        )

    def test_cannot_create_book_with_invalid_cover(self):
        self.client.force_authenticate(user=self.admin)

        payload = {
            "title": "Invalid Book",
            "author": "Test Author",
            "cover": "OTHER",
            "inventory": 5,
            "daily_fee": "1.50",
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

    def test_cannot_create_book_with_negative_fee(self):
        self.client.force_authenticate(user=self.admin)

        payload = {
            "title": "Invalid Fee",
            "author": "Test Author",
            "cover": "HARD",
            "inventory": 5,
            "daily_fee": "-2.50",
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
