"""
Configuration pytest globale pour TechMarket.

On force SQLite pendant les tests (même si le projet est configuré pour MySQL
en développement) : les tests sont ainsi rapides, isolés, et ne nécessitent
pas que XAMPP/MySQL soit démarré pour les lancer.
"""

import os

os.environ.setdefault('USE_SQLITE', '1')

import pytest
from decimal import Decimal

from django.contrib.auth import get_user_model

from catalog.models import Category, Product

User = get_user_model()


@pytest.fixture
def category(db):
    return Category.objects.create(name='Smartphones', icon='📱')


@pytest.fixture
def other_category(db):
    return Category.objects.create(name='Ordinateurs portables', icon='💻')


@pytest.fixture
def product(db, category):
    return Product.objects.create(
        category=category,
        name='iPhone 15',
        brand='Apple',
        description='Un excellent smartphone.',
        price=Decimal('11999.00'),
        old_price=Decimal('12999.00'),
        stock=10,
        is_active=True,
        is_featured=True,
    )


@pytest.fixture
def out_of_stock_product(db, category):
    return Product.objects.create(
        category=category,
        name='Produit épuisé',
        price=Decimal('999.00'),
        stock=0,
        is_active=True,
    )


@pytest.fixture
def inactive_product(db, category):
    return Product.objects.create(
        category=category,
        name='Produit désactivé',
        price=Decimal('500.00'),
        stock=5,
        is_active=False,
    )


@pytest.fixture
def customer_user(db):
    return User.objects.create_user(
        username='client_test',
        email='client_test@techmarket.ma',
        password='motdepasse123',
        first_name='Reda',
        last_name='Test',
        phone='0600000000',
        address='12 Rue Test',
        city='Casablanca',
    )


@pytest.fixture
def other_customer(db):
    return User.objects.create_user(
        username='autre_client',
        email='autre@techmarket.ma',
        password='motdepasse123',
    )


@pytest.fixture
def admin_user(db):
    return User.objects.create_superuser(
        username='admin_test',
        email='admin_test@techmarket.ma',
        password='motdepasse123',
    )


@pytest.fixture
def customer_client(client, customer_user):
    client.login(username='client_test', password='motdepasse123')
    return client


@pytest.fixture
def admin_client_logged(client, admin_user):
    client.login(username='admin_test', password='motdepasse123')
    return client
