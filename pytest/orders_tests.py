import pytest
from django.urls import reverse

from orders.models import Order, OrderItem


@pytest.mark.django_db
class TestCheckoutView:
    def test_checkout_requires_login(self, client):
        response = client.get(reverse('orders:checkout'))
        assert response.status_code == 302
        assert '/compte/login/' in response.url

    def test_checkout_redirects_if_cart_empty(self, customer_client):
        response = customer_client.get(reverse('orders:checkout'), follow=True)
        assert response.status_code == 200
        messages = list(response.context['messages'])
        assert any('vide' in str(m).lower() for m in messages)

    def test_checkout_page_ok_with_items_in_cart(self, customer_client, product):
        customer_client.post(reverse('cart:cart_add', args=[product.id]), {'quantity': 1})
        response = customer_client.get(reverse('orders:checkout'))
        assert response.status_code == 200

    def test_checkout_creates_order_and_clears_cart(self, customer_client, customer_user, product):
        customer_client.post(reverse('cart:cart_add', args=[product.id]), {'quantity': 2})

        response = customer_client.post(reverse('orders:checkout'), {
            'full_name': 'Reda Test',
            'phone': '0600000000',
            'address': '12 Rue Test',
            'city': 'Casablanca',
            'notes': '',
        })

        assert response.status_code == 302
        order = Order.objects.get(user=customer_user)
        assert order.items.count() == 1
        assert order.items.first().quantity == 2
        assert order.status == 'pending'

        customer_client.get(reverse('cart:cart_detail'))  # consomme les messages flash en attente
        cart_response = customer_client.get(reverse('cart:cart_detail'))
        assert 'Votre panier est vide' in cart_response.content.decode()

    def test_checkout_decrements_product_stock(self, customer_client, customer_user, product):
        initial_stock = product.stock
        customer_client.post(reverse('cart:cart_add', args=[product.id]), {'quantity': 3})
        customer_client.post(reverse('orders:checkout'), {
            'full_name': 'Reda Test', 'phone': '0600000000',
            'address': '12 Rue Test', 'city': 'Casablanca', 'notes': '',
        })
        product.refresh_from_db()
        assert product.stock == initial_stock - 3

    def test_checkout_total_price_matches_cart(self, customer_client, customer_user, product):
        customer_client.post(reverse('cart:cart_add', args=[product.id]), {'quantity': 2})
        customer_client.post(reverse('orders:checkout'), {
            'full_name': 'Reda Test', 'phone': '0600000000',
            'address': '12 Rue Test', 'city': 'Casablanca', 'notes': '',
        })
        order = Order.objects.get(user=customer_user)
        assert order.total_price == product.price * 2


@pytest.mark.django_db
class TestOrderHistoryView:
    def test_history_requires_login(self, client):
        response = client.get(reverse('orders:order_history'))
        assert response.status_code == 302

    def test_history_shows_only_own_orders(self, customer_client, customer_user, other_customer, product):
        own_order = Order.objects.create(
            user=customer_user, full_name='Reda', phone='0600000000',
            address='A', city='Casablanca',
        )
        other_order = Order.objects.create(
            user=other_customer, full_name='Autre', phone='0611111111',
            address='B', city='Rabat',
        )
        response = customer_client.get(reverse('orders:order_history'))
        content = response.content.decode()
        assert f'#{own_order.id}' in content
        assert f'#{other_order.id}' not in content


@pytest.mark.django_db
class TestOrderDetailView:
    def test_cannot_view_another_users_order(self, customer_client, other_customer):
        other_order = Order.objects.create(
            user=other_customer, full_name='Autre', phone='0611111111',
            address='B', city='Rabat',
        )
        response = customer_client.get(reverse('orders:order_detail', args=[other_order.id]))
        assert response.status_code == 404

    def test_can_view_own_order(self, customer_client, customer_user):
        order = Order.objects.create(
            user=customer_user, full_name='Reda', phone='0600000000',
            address='A', city='Casablanca',
        )
        response = customer_client.get(reverse('orders:order_detail', args=[order.id]))
        assert response.status_code == 200


@pytest.mark.django_db
class TestOrderModel:
    def test_total_price_sums_items(self, customer_user, product):
        order = Order.objects.create(
            user=customer_user, full_name='Reda', phone='0600000000',
            address='A', city='Casablanca',
        )
        OrderItem.objects.create(order=order, product=product, product_name=product.name,
                                  price=product.price, quantity=3)
        assert order.total_price == product.price * 3

    def test_str_representation(self, customer_user):
        order = Order.objects.create(
            user=customer_user, full_name='Reda', phone='0600000000',
            address='A', city='Casablanca',
        )
        assert str(order) == f'Commande #{order.pk} - Reda'
