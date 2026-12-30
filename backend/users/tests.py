from unittest.mock import patch

from django.test import override_settings
from rest_framework.test import APITestCase

from users.models import CustomUser
from users.serializers import UserRegisterationSerializer


class LocalServiceTests(APITestCase):
    def setUp(self):
        self.user = CustomUser.objects.create_user(email='owner@example.com', password='test-password')

    def test_duplicate_registration_is_validation_error(self):
        serializer = UserRegisterationSerializer(data={
            'email': self.user.email, 'password': 'test-password',
            'full_name': 'Owner', 'accept_terms': True,
        })
        self.assertFalse(serializer.is_valid())
        self.assertIn('email', serializer.errors)

    def test_login_shop_and_usage_flow(self):
        login = self.client.post('/api/login/', {'email': self.user.email, 'password': 'test-password'})
        self.assertEqual(login.status_code, 200)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")
        self.assertEqual(self.client.get('/api/whoami/').status_code, 200)
        created = self.client.post('/api/shops/', {
            'shop_id': 'local-shop', 'shop_name': 'Local Shop', 'company_name': 'Local Co',
            'business_registration_number': '1234567890', 'contact_phone': '01012345678',
        })
        self.assertEqual(created.status_code, 201, created.data)
        adjusted = self.client.post('/api/shops/local-shop/adjust_quota/', {'amount': -1})
        self.assertEqual(adjusted.status_code, 200, adjusted.data)
        self.assertEqual(adjusted.data['count'], created.data['count'] - 1)
        usage = self.client.get('/api/shops/local-shop/usage/')
        self.assertEqual(usage.status_code, 200)
        self.assertEqual(usage.data[0]['used_requests'], 1)
        stranger = CustomUser.objects.create_user(email='stranger@example.com', password='test-password')
        self.client.force_authenticate(stranger)
        self.assertEqual(self.client.get('/api/shops/local-shop/').status_code, 404)

    @override_settings(AI_ENABLED=False)
    @patch('users.views.GeminiAPIService.generate')
    def test_disabled_ai_never_calls_provider(self, generate):
        self.client.force_authenticate(self.user)
        self.assertEqual(self.client.post('/api/generate/', {}).status_code, 503)
        generate.assert_not_called()
