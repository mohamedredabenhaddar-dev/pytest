import pytest
from django.urls import reverse

from catalog.models import Category, Product
from orders.models import Order


@pytest.mark.django_db
class TestAdminAccessControl:
    """Le panel admin ne doit être accessible qu'aux membres du staff."""

    def test_dashboard_requires_login(self, client):
        response = client.get(reverse('adminpanel:dashboard'))
        assert response.status_code == 302
        assert '/compte/login/' in response.url

    def test_dashboard_forbidden_for_regular_customer(self, customer_client):
        response = customer_client.get(reverse('adminpanel:dashboard'), follow=True)
        # redirigé vers l'accueil, pas d'accès au dashboard
        assert response.redirect_chain[-1][0] == reverse('catalog:home')

    def test_dashboard_accessible_for_staff(self, admin_client_logged):
        response = admin_client_logged.get(reverse('adminpanel:dashboard'))
        assert response.status_code == 200

    def test_product_list_forbidden_for_customer(self, customer_client):
        response = customer_client.get(reverse('adminpanel:product_list'), follow=True)
        assert response.redirect_chain[-1][0] == reverse('catalog:home')


@pytest.mark.django_db
class TestDashboardStats:
    def test_dashboard_shows_correct_counts(self, admin_client_logged, product, category):
        response = admin_client_logged.get(reverse('adminpanel:dashboard'))
        assert response.status_code == 200
        assert response.context['total_products'] == Product.objects.count()
        assert response.context['total_categories'] == Category.objects.count()


@pytest.mark.django_db
class TestProductCRUD:
    def test_create_product(self, admin_client_logged, category):
        response = admin_client_logged.post(reverse('adminpanel:product_create'), {
            'category': category.id,
            'name': 'Nouveau produit',
            'brand': 'TestBrand',
            'description': 'Description test',
            'price': '999.00',
            'stock': 10,
            'is_featured': False,
            'is_active': True,
        })
        assert response.status_code == 302
        assert Product.objects.filter(name='Nouveau produit').exists()

    def test_update_product(self, admin_client_logged, product):
        response = admin_client_logged.post(
            reverse('adminpanel:product_update', args=[product.id]), {
                'category': product.category.id,
                'name': 'Nom modifié',
                'brand': product.brand,
                'description': product.description,
                'price': str(product.price),
                'stock': product.stock,
                'is_featured': product.is_featured,
                'is_active': product.is_active,
            })
        assert response.status_code == 302
        product.refresh_from_db()
        assert product.name == 'Nom modifié'

    def test_delete_product_requires_confirmation_page(self, admin_client_logged, product):
        response = admin_client_logged.get(reverse('adminpanel:product_delete', args=[product.id]))
        assert response.status_code == 200
        assert Product.objects.filter(id=product.id).exists()

    def test_delete_product_via_post(self, admin_client_logged, product):
        response = admin_client_logged.post(reverse('adminpanel:product_delete', args=[product.id]))
        assert response.status_code == 302
        assert Product.objects.filter(id=product.id).exists() is False


@pytest.mark.django_db
class TestCategoryCRUD:
    def test_create_category(self, admin_client_logged):
        response = admin_client_logged.post(reverse('adminpanel:category_create'), {
            'name': 'Nouvelle catégorie',
            'icon': '🎧',
        })
        assert response.status_code == 302
        assert Category.objects.filter(name='Nouvelle catégorie').exists()

    def test_delete_category(self, admin_client_logged, category):
        response = admin_client_logged.post(reverse('adminpanel:category_delete', args=[category.id]))
        assert response.status_code == 302
        assert Category.objects.filter(id=category.id).exists() is False


@pytest.mark.django_db
class TestOrderManagement:
    def test_order_list_status_ok(self, admin_client_logged):
        response = admin_client_logged.get(reverse('adminpanel:order_list'))
        assert response.status_code == 200

    def test_update_order_status(self, admin_client_logged, customer_user):
        order = Order.objects.create(
            user=customer_user, full_name='Reda', phone='0600000000',
            address='A', city='Casablanca', status='pending',
        )
        response = admin_client_logged.post(
            reverse('adminpanel:order_detail', args=[order.id]),
            {'status': 'confirmed'},
        )
        assert response.status_code == 302
        order.refresh_from_db()
        assert order.status == 'confirmed'

    def test_order_list_filters_by_status(self, admin_client_logged, customer_user):
        Order.objects.create(user=customer_user, full_name='A', phone='0600000000',
                              address='A', city='Casablanca', status='pending')
        Order.objects.create(user=customer_user, full_name='B', phone='0600000000',
                              address='B', city='Rabat', status='delivered')
        response = admin_client_logged.get(reverse('adminpanel:order_list'), {'status': 'delivered'})
        content = response.content.decode()
        assert 'Livrée' in content
