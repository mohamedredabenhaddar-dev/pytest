import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

User = get_user_model()


@pytest.mark.django_db
class TestRegisterView:
    def test_register_page_status_ok(self, client):
        response = client.get(reverse('accounts:register'))
        assert response.status_code == 200

    def test_register_creates_user_and_logs_in(self, client):
        response = client.post(reverse('accounts:register'), {
            'username': 'nouveau_client',
            'first_name': 'Nouveau',
            'last_name': 'Client',
            'email': 'nouveau@techmarket.ma',
            'phone': '0611111111',
            'address': '1 Rue Test',
            'city': 'Rabat',
            'password1': 'MotDePasse123!',
            'password2': 'MotDePasse123!',
        })
        assert response.status_code == 302
        assert User.objects.filter(username='nouveau_client').exists()

    def test_register_rejects_duplicate_email(self, client, customer_user):
        response = client.post(reverse('accounts:register'), {
            'username': 'autre_pseudo',
            'first_name': 'A',
            'last_name': 'B',
            'email': customer_user.email,
            'password1': 'MotDePasse123!',
            'password2': 'MotDePasse123!',
        })
        assert response.status_code == 200  # ré-affiche le formulaire avec erreur
        assert User.objects.filter(username='autre_pseudo').exists() is False

    def test_register_rejects_mismatched_passwords(self, client):
        response = client.post(reverse('accounts:register'), {
            'username': 'test_mismatch',
            'first_name': 'A',
            'last_name': 'B',
            'email': 'mismatch@techmarket.ma',
            'password1': 'MotDePasse123!',
            'password2': 'AutreMotDePasse!',
        })
        assert User.objects.filter(username='test_mismatch').exists() is False


@pytest.mark.django_db
class TestLoginView:
    def test_login_page_status_ok(self, client):
        response = client.get(reverse('accounts:login'))
        assert response.status_code == 200

    def test_login_success_redirects(self, client, customer_user):
        response = client.post(reverse('accounts:login'), {
            'username': 'client_test',
            'password': 'motdepasse123',
        })
        assert response.status_code == 302

    def test_login_wrong_password_fails(self, client, customer_user):
        response = client.post(reverse('accounts:login'), {
            'username': 'client_test',
            'password': 'mauvais_mdp',
        })
        assert response.status_code == 200
        assert response.wsgi_request.user.is_authenticated is False


@pytest.mark.django_db
class TestProfileView:
    def test_profile_requires_login(self, client):
        response = client.get(reverse('accounts:profile'))
        assert response.status_code == 302
        assert '/compte/login/' in response.url

    def test_profile_status_ok_when_logged_in(self, customer_client):
        response = customer_client.get(reverse('accounts:profile'))
        assert response.status_code == 200

    def test_profile_update(self, customer_client, customer_user):
        response = customer_client.post(reverse('accounts:profile'), {
            'first_name': 'RedaModifie',
            'last_name': customer_user.last_name,
            'email': customer_user.email,
            'phone': '0699999999',
            'address': customer_user.address,
            'city': customer_user.city,
        })
        assert response.status_code == 302
        customer_user.refresh_from_db()
        assert customer_user.first_name == 'RedaModifie'
        assert customer_user.phone == '0699999999'


@pytest.mark.django_db
class TestLogoutView:
    def test_logout_redirects_and_clears_session(self, customer_client):
        response = customer_client.get(reverse('accounts:logout'))
        assert response.status_code == 302
        response = customer_client.get(reverse('accounts:profile'))
        assert response.status_code == 302  # plus authentifié -> redirigé vers login
