
from django.contrib.auth import get_user_model
from django.urls import reverse

from rest_framework import status
from rest_framework.test import APITestCase


class UserAPITests(APITestCase):
    def setUp(self):
        self.user_model = get_user_model()

        self.user = self.user_model.objects.create_user(
            email="reader@example.com",
            password="TestPass123!",
            first_name="Alex",
            last_name="Test",
        )

        self.register_url = reverse("create_user")
        self.token_url = reverse("token_obtain_pair")
        self.refresh_url = reverse("token_refresh")
        self.profile_url = reverse("me")

    def test_user_registration(self):
        payload = {
            "email": "newuser@example.com",
            "password": "NewPass123!",
            "first_name": "John",
            "last_name": "Smith",
        }

        response = self.client.post(
            self.register_url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        user = self.user_model.objects.get(
            email="newuser@example.com"
        )

        self.assertTrue(user.check_password("NewPass123!"))
        self.assertEqual(user.first_name, "John")

    def test_password_is_not_returned_after_registration(self):
        payload = {
            "email": "newuser@example.com",
            "password": "NewPass123!",
        }

        response = self.client.post(
            self.register_url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )
        self.assertNotIn("password", response.data)

    def test_cannot_register_duplicate_email(self):
        payload = {
            "email": "reader@example.com",
            "password": "AnotherPass123!",
        }

        response = self.client.post(
            self.register_url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_jwt_login(self):
        payload = {
            "email": "reader@example.com",
            "password": "TestPass123!",
        }

        response = self.client.post(
            self.token_url,
            payload,
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)

    def test_jwt_login_with_invalid_password(self):
        payload = {
            "email": "reader@example.com",
            "password": "WrongPassword123!",
        }

        response = self.client.post(
            self.token_url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_jwt_refresh(self):
        login_response = self.client.post(
            self.token_url,
            {
                "email": "reader@example.com",
                "password": "TestPass123!",
            },
            format="json",
        )

        self.assertEqual(
            login_response.status_code,
            status.HTTP_200_OK,
        )

        refresh_token = login_response.data["refresh"]

        response = self.client.post(
            self.refresh_url,
            {"refresh": refresh_token},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)

    def test_anonymous_user_cannot_view_profile(self):
        response = self.client.get(self.profile_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_authenticated_user_can_view_profile(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.get(self.profile_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response.data["email"],
            "reader@example.com",
        )
        self.assertEqual(response.data["first_name"], "Alex")
        self.assertNotIn("password", response.data)

    def test_authenticated_user_can_update_profile(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.patch(
            self.profile_url,
            {
                "first_name": "Oleksii",
                "last_name": "Updated",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.user.refresh_from_db()

        self.assertEqual(self.user.first_name, "Oleksii")
        self.assertEqual(self.user.last_name, "Updated")

    def test_user_cannot_change_own_id(self):
        self.client.force_authenticate(user=self.user)

        original_id = self.user.id

        response = self.client.patch(
            self.profile_url,
            {
                "id": original_id + 100,
                "first_name": "Updated",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.user.refresh_from_db()
        self.assertEqual(self.user.id, original_id)

    def test_jwt_access_token_can_access_profile(self):
        login_response = self.client.post(
            self.token_url,
            {
                "email": "reader@example.com",
                "password": "TestPass123!",
            },
            format="json",
        )

        access_token = login_response.data["access"]

        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {access_token}"
        )

        response = self.client.get(self.profile_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response.data["email"],
            "reader@example.com",
        )
