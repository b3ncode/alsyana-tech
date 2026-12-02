from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Customer, Device


class StoredXssRegressionTests(TestCase):
    def setUp(self):
        user = get_user_model().objects.create_user(
            username="tester",
            password="test-password",
        )
        self.client.force_login(user)

    def test_customer_list_safely_escapes_device_confirmation_text(self):
        customer = Customer.objects.create(name="عميل", phone="123")
        device = Device.objects.create(
            customer=customer,
            brand='"><script>window.xss=true</script>',
            model='";alert(1);//',
        )

        response = self.client.get(reverse("customer_list"))

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'onsubmit="', html=True)
        self.assertContains(
            response,
            'data-confirm="تحذف الجهاز ',
            html=False,
        )
        self.assertContains(response, "&lt;script&gt;", html=False)
        self.assertNotContains(response, '<script>window.xss=true</script>', html=False)
