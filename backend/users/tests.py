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

    @override_settings(AI_ENABLED=True)
    @patch('users.views.GeminiAPIService.generate')
    def test_three_images_across_shops_and_retry_after_failure(self, generate):
        from io import BytesIO
        from PIL import Image
        from django.core.files.uploadedfile import SimpleUploadedFile
        from users.models import ShopProfile

        self.client.force_authenticate(self.user)
        shops = [
            ShopProfile.objects.create(owner=self.user, shop_id=name, shop_name=name,
                                       business_registration_number=str(1000000000 + index))
            for index, name in enumerate(['first', 'second'])
        ]
        image = BytesIO()
        Image.new('RGB', (4, 4)).save(image, 'PNG')

        def submit(shop):
            return self.client.post('/api/generate/', {
                'shop_id': shop.shop_id, 'customer_id': shop.shop_id,
                'product_image': SimpleUploadedFile('item.png', image.getvalue()),
                'person_image': SimpleUploadedFile('person.png', image.getvalue()),
            }, format='multipart')

        generate.side_effect = RuntimeError('provider unavailable')
        self.assertEqual(submit(shops[0]).status_code, 500)
        shops[0].refresh_from_db()
        self.assertEqual(shops[0].count, shops[0].monthly_quota)

        def in_progress(**kwargs):
            blocked.append(submit(shops[1]).status_code)
            return BytesIO(image.getvalue()), 10

        blocked = []
        generate.side_effect = in_progress
        self.assertEqual(submit(shops[0]).status_code, 200)
        self.assertEqual(blocked, [409])
        generate.side_effect = None
        generate.return_value = (BytesIO(image.getvalue()), 10)
        self.assertEqual(submit(shops[0]).status_code, 200)
        shops[0].delete()
        self.assertEqual(submit(shops[1]).status_code, 200)
        self.user.refresh_from_db()
        detail = self.client.get('/api/shops/second/')
        self.assertEqual(detail.data['generations_remaining'], 0)
        self.assertEqual(submit(shops[1]).status_code, 409)
        self.assertEqual(generate.call_count, 4)
        shops[1].refresh_from_db()
        self.assertEqual(shops[1].count, shops[1].monthly_quota - 1)
