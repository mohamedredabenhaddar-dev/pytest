import pytest
from decimal import Decimal
from django.urls import reverse

from cart.cart import Cart


# ---------------------------------------------------------------------------
# Classe Cart (logique panier en session)
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestCartClass:
    def test_add_product_increases_length(self, client, product):
        session = client.session
        request = _fake_request(session)
        cart = Cart(request)
        cart.add(product, quantity=2)
        assert len(cart) == 2

    def test_add_same_product_twice_accumulates_quantity(self, client, product):
        request = _fake_request(client.session)
        cart = Cart(request)
        cart.add(product, quantity=1)
        cart.add(product, quantity=2)
        assert len(cart) == 3

    def test_add_cannot_exceed_stock(self, client, product):
        request = _fake_request(client.session)
        cart = Cart(request)
        cart.add(product, quantity=999, override_quantity=True)
        items = list(cart)
        assert items[0]['quantity'] == product.stock

    def test_remove_product(self, client, product):
        request = _fake_request(client.session)
        cart = Cart(request)
        cart.add(product, quantity=1)
        cart.remove(product)
        assert len(cart) == 0

    def test_clear_empties_cart(self, client, product):
        request = _fake_request(client.session)
        cart = Cart(request)
        cart.add(product, quantity=3)
        cart.clear()
        assert len(cart) == 0

    def test_total_price_calculation(self, client, product):
        request = _fake_request(client.session)
        cart = Cart(request)
        cart.add(product, quantity=2)
        assert cart.get_total_price() == product.price * 2


def _fake_request(session):
    class FakeRequest:
        pass
    req = FakeRequest()
    req.session = session
    return req


# ---------------------------------------------------------------------------
# Vues
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestCartViews:
    def test_cart_detail_status_ok(self, client):
        response = client.get(reverse('cart:cart_detail'))
        assert response.status_code == 200

    def test_add_to_cart_via_post(self, client, product):
        response = client.post(reverse('cart:cart_add', args=[product.id]), {'quantity': 2})
        assert response.status_code == 302
        cart_response = client.get(reverse('cart:cart_detail'))
        assert product.name.encode() in cart_response.content

    def test_add_to_cart_requires_post(self, client, product):
        response = client.get(reverse('cart:cart_add', args=[product.id]))
        assert response.status_code == 405

    def test_add_out_of_stock_product_shows_error(self, client, out_of_stock_product):
        response = client.post(
            reverse('cart:cart_add', args=[out_of_stock_product.id]),
            {'quantity': 1}, follow=True,
        )
        messages = list(response.context['messages'])
        assert any('rupture' in str(m).lower() for m in messages)

    def test_remove_from_cart(self, client, product):
        client.post(reverse('cart:cart_add', args=[product.id]), {'quantity': 1})
        client.post(reverse('cart:cart_remove', args=[product.id]))
        client.get(reverse('cart:cart_detail'))  # consomme les messages flash en attente
        cart_response = client.get(reverse('cart:cart_detail'))
        assert 'Votre panier est vide' in cart_response.content.decode()

    def test_update_cart_quantity(self, client, product):
        client.post(reverse('cart:cart_add', args=[product.id]), {'quantity': 1})
        client.post(reverse('cart:cart_update', args=[product.id]), {'quantity': 5})
        cart_response = client.get(reverse('cart:cart_detail'))
        assert b'value="5"' in cart_response.content
