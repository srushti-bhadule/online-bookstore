from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model


User = get_user_model()


class AuthenticationTests(TestCase):
    def setUp(self):
        # Regular user
        self.user = User.objects.create_user(
            username="user1",
            email="user1@example.com",
            password="userpass123",
            user_type="user",
        )

        # Custom admin user (not Django superuser)
        self.custom_admin = User.objects.create_user(
            username="admin1",
            email="admin1@example.com",
            password="adminpass123",
            user_type="admin",
            is_staff=False,
        )

        # Django superuser
        self.superuser = User.objects.create_superuser(
            username="super",
            email="super@example.com",
            password="superpass123",
        )

    def test_user_login_with_username_success(self):
        url = reverse("login")
        resp = self.client.post(url, {"username": "user1", "password": "userpass123"}, follow=True)
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp.wsgi_request.user.is_authenticated)
        self.assertEqual(resp.wsgi_request.user.username, "user1")

    def test_user_login_with_email_success(self):
        url = reverse("login")
        resp = self.client.post(url, {"username": "user1@example.com", "password": "userpass123"}, follow=True)
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp.wsgi_request.user.is_authenticated)
        self.assertEqual(resp.wsgi_request.user.username, "user1")

    def test_admin_login_with_custom_admin_success(self):
        url = reverse("adminlogin")
        resp = self.client.post(url, {"username": "admin1", "password": "adminpass123"})
        # Expect redirect to admin dashboard
        self.assertEqual(resp.status_code, 302)
        self.assertIn("adminapp", resp.url)

    def test_admin_login_rejects_regular_user(self):
        url = reverse("adminlogin")
        resp = self.client.post(url, {"username": "user1", "password": "userpass123"}, follow=True)
        # Should not redirect to admin dashboard, stays on page with error
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "not authorized", status_code=200)

    def test_admin_login_allows_superuser(self):
        url = reverse("adminlogin")
        resp = self.client.post(url, {"username": "super", "password": "superpass123"})
        self.assertEqual(resp.status_code, 302)
        self.assertIn("adminapp", resp.url)
