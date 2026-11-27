from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Bag, Order, OrderItem


def make_bag(name="Sac test", price="100.00", stock=5):
    return Bag.objects.create(
        name=name, description="desc", price=Decimal(price), stock=stock, image="bags/x.jpg"
    )


class PagesTests(TestCase):
    def test_home_and_cart_load(self):
        make_bag()
        self.assertEqual(self.client.get(reverse("home")).status_code, 200)
        self.assertEqual(self.client.get(reverse("cart")).status_code, 200)

    def test_newsletter_page_loads(self):
        self.assertEqual(self.client.get(reverse("newsletter")).status_code, 200)

    def test_sales_statistics_requires_staff(self):
        response = self.client.get(reverse("sales_statistics"))
        self.assertEqual(response.status_code, 302)  # redirigé vers la connexion
        User = get_user_model()
        User.objects.create_user("boss", password="pw-test-12345", is_staff=True)
        self.client.login(username="boss", password="pw-test-12345")
        self.assertEqual(self.client.get(reverse("sales_statistics")).status_code, 200)


class CartTests(TestCase):
    def test_add_to_cart_requires_post(self):
        bag = make_bag()
        self.assertEqual(self.client.get(reverse("add_to_cart", args=[bag.id])).status_code, 405)

    def test_add_to_cart_respects_stock_including_what_is_already_in_cart(self):
        bag = make_bag(stock=3)
        url = reverse("add_to_cart", args=[bag.id])
        ajax = {"HTTP_X_REQUESTED_WITH": "XMLHttpRequest"}
        self.assertEqual(self.client.post(url, {"quantity": 2}, **ajax).status_code, 200)
        self.assertEqual(self.client.post(url, {"quantity": 2}, **ajax).status_code, 400)  # 2+2 > 3
        self.assertEqual(self.client.session["cart"], [{"id": bag.id, "quantity": 2}])

    def test_invalid_quantity_is_rejected(self):
        bag = make_bag()
        response = self.client.post(
            reverse("add_to_cart", args=[bag.id]), {"quantity": "abc"},
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(response.status_code, 400)


class OrderTests(TestCase):
    def test_place_order_creates_order_and_decrements_stock(self):
        bag = make_bag(price="50.00", stock=5)
        session = self.client.session
        session["cart"] = [{"id": bag.id, "quantity": 2}]
        session.save()
        self.client.post(reverse("place_order"))
        bag.refresh_from_db()
        self.assertEqual(bag.stock, 3)
        order = Order.objects.get()
        self.assertEqual(order.total, Decimal("100.00"))
        self.assertEqual(OrderItem.objects.filter(order=order).count(), 1)
        self.assertEqual(self.client.session["cart"], [])

    def test_place_order_is_all_or_nothing(self):
        ok_bag, low_bag = make_bag("A", stock=5), make_bag("B", stock=1)
        session = self.client.session
        session["cart"] = [
            {"id": ok_bag.id, "quantity": 2},
            {"id": low_bag.id, "quantity": 3},   # dépasse le stock
        ]
        session.save()
        self.client.post(reverse("place_order"))
        ok_bag.refresh_from_db()
        self.assertEqual(ok_bag.stock, 5)        # rien n'a été retiré
        self.assertEqual(Order.objects.count(), 0)
