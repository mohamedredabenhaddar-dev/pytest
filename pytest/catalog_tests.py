import pytest
from django.urls import reverse

from catalog.models import Category, Product


# ---------------------------------------------------------------------------
# Modèles
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestCategoryModel:
    def test_slug_auto_generated(self):
        cat = Category.objects.create(name='Composants PC')
        assert cat.slug == 'composants-pc'

    def test_str_returns_name(self, category):
        assert str(category) == 'Smartphones'


@pytest.mark.django_db
class TestProductModel:
    def test_slug_auto_generated(self, category):
        product = Product.objects.create(category=category, name='Galaxy S24', price=10000, stock=5)
        assert product.slug == 'galaxy-s24'

    def test_slug_unique_when_duplicate_name(self, category):
        p1 = Product.objects.create(category=category, name='Galaxy S24', price=10000, stock=5)
        p2 = Product.objects.create(category=category, name='Galaxy S24', price=9000, stock=3)
        assert p1.slug == 'galaxy-s24'
        assert p2.slug != p1.slug
        assert p2.slug.startswith('galaxy-s24')

    def test_in_stock_true_when_stock_positive(self, product):
        assert product.in_stock is True

    def test_in_stock_false_when_no_stock(self, out_of_stock_product):
        assert out_of_stock_product.in_stock is False

    def test_discount_percent_calculated(self, product):
        # price=11999, old_price=12999 -> ~7.7% -> arrondi
        assert product.discount_percent == round((12999 - 11999) / 12999 * 100)

    def test_discount_percent_zero_without_old_price(self, category):
        product = Product.objects.create(category=category, name='Sans promo', price=100, stock=1)
        assert product.discount_percent == 0


# ---------------------------------------------------------------------------
# Vues
# ---------------------------------------------------------------------------

@pytest.mark.django_db
class TestHomeView:
    def test_home_status_ok(self, client):
        response = client.get(reverse('catalog:home'))
        assert response.status_code == 200

    def test_home_shows_featured_products(self, client, product):
        response = client.get(reverse('catalog:home'))
        assert product.name.encode() in response.content


@pytest.mark.django_db
class TestProductListView:
    def test_list_status_ok(self, client):
        response = client.get(reverse('catalog:product_list'))
        assert response.status_code == 200

    def test_list_excludes_inactive_products(self, client, inactive_product):
        response = client.get(reverse('catalog:product_list'))
        assert inactive_product.name.encode() not in response.content

    def test_search_filters_by_name(self, client, product, other_category):
        other_product = Product.objects.create(
            category=other_category, name='Dell XPS 13', price=15000, stock=5,
        )
        response = client.get(reverse('catalog:product_list'), {'q': 'iPhone'})
        assert product.name.encode() in response.content
        assert other_product.name.encode() not in response.content

    def test_filter_by_category(self, client, product, other_category):
        other_product = Product.objects.create(
            category=other_category, name='Dell XPS 13', price=15000, stock=5,
        )
        response = client.get(reverse('catalog:product_list'), {'category': other_category.slug})
        assert other_product.name.encode() in response.content
        assert product.name.encode() not in response.content

    def test_price_range_filter(self, client, product):
        response = client.get(reverse('catalog:product_list'), {'min_price': 20000})
        assert product.name.encode() not in response.content

    def test_sort_price_ascending(self, client, category):
        cheap = Product.objects.create(category=category, name='Cheap', price=100, stock=1)
        expensive = Product.objects.create(category=category, name='Expensive', price=9000, stock=1)
        response = client.get(reverse('catalog:product_list'), {'sort': 'price_asc'})
        content = response.content.decode()
        assert content.index('Cheap') < content.index('Expensive')


@pytest.mark.django_db
class TestCategoryView:
    def test_category_status_ok(self, client, category):
        response = client.get(reverse('catalog:category', args=[category.slug]))
        assert response.status_code == 200

    def test_category_404_for_unknown_slug(self, client):
        response = client.get(reverse('catalog:category', args=['inexistant']))
        assert response.status_code == 404

    def test_category_only_shows_own_products(self, client, product, other_category):
        other_product = Product.objects.create(
            category=other_category, name='Dell XPS 13', price=15000, stock=5,
        )
        response = client.get(reverse('catalog:category', args=[other_category.slug]))
        assert other_product.name.encode() in response.content
        assert product.name.encode() not in response.content


@pytest.mark.django_db
class TestProductDetailView:
    def test_detail_status_ok(self, client, product):
        response = client.get(reverse('catalog:product_detail', args=[product.slug]))
        assert response.status_code == 200
        assert product.name.encode() in response.content

    def test_detail_404_for_inactive_product(self, client, inactive_product):
        response = client.get(reverse('catalog:product_detail', args=[inactive_product.slug]))
        assert response.status_code == 404

    def test_detail_404_for_unknown_slug(self, client):
        response = client.get(reverse('catalog:product_detail', args=['inexistant']))
        assert response.status_code == 404
