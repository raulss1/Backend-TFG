import pytest
from django.contrib.auth import get_user_model
from django.core import mail

from tests.conftest import PASSWORD

User = get_user_model()

LOGIN_URL = '/api/authentication/login/'
USER_URL = '/api/authentication/user/'


@pytest.mark.django_db
class TestAccessControl:
    @pytest.mark.parametrize('method, url', [
        ('get', '/api/my-tickets/'),
        ('get', '/api/tickets/'),
        ('post', '/api/getExpensesMonth/'),
        ('get', USER_URL),
    ])
    def test_protected_endpoints_require_authentication(self, api_client, method, url):
        response = getattr(api_client, method)(url)
        assert response.status_code == 401


@pytest.mark.django_db
class TestLogin:
    def test_login_with_username_sets_httponly_jwt_cookies(self, api_client, user):
        response = api_client.post(LOGIN_URL, {'username': 'ana', 'password': PASSWORD}, format='json')

        assert response.status_code == 200
        assert response.data['user']['username'] == 'ana'
        assert response.data['user']['profile']['role'] == 'USER'

        access_cookie = response.cookies['jwt-auth-token']
        assert access_cookie.value
        assert access_cookie['httponly']
        assert response.cookies['jwt-refresh-token'].value

    def test_login_with_email(self, api_client, user):
        response = api_client.post(
            LOGIN_URL, {'username': 'ana@example.com', 'password': PASSWORD}, format='json'
        )
        assert response.status_code == 200
        assert response.data['user']['email'] == 'ana@example.com'

    def test_cookie_from_login_authenticates_next_requests(self, api_client, user):
        api_client.post(LOGIN_URL, {'username': 'ana', 'password': PASSWORD}, format='json')

        response = api_client.get(USER_URL)

        assert response.status_code == 200
        assert response.data['username'] == 'ana'

    @pytest.mark.parametrize('username, password', [
        ('ana', 'incorrecta'),
        ('nadie', PASSWORD),
        ('nadie@example.com', PASSWORD),
    ])
    def test_invalid_credentials_are_rejected(self, api_client, user, username, password):
        response = api_client.post(LOGIN_URL, {'username': username, 'password': password}, format='json')

        assert response.status_code == 400
        assert 'jwt-auth-token' not in response.cookies

    def test_unverified_email_cannot_log_in(self, api_client, make_user):
        make_user('pendiente', verified=False)

        response = api_client.post(
            LOGIN_URL, {'username': 'pendiente', 'password': PASSWORD}, format='json'
        )

        assert response.status_code == 400
        assert 'E-mail is not verified.' in str(response.data)


@pytest.mark.django_db
class TestBearerToken:
    def test_token_pair_grants_access_with_bearer_header(self, api_client, user):
        response = api_client.post('/api/token/', {'username': 'ana', 'password': PASSWORD}, format='json')
        assert response.status_code == 200
        assert {'access', 'refresh'} <= response.data.keys()

        api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.data['access']}")
        assert api_client.get('/api/my-tickets/').status_code == 200

    def test_invalid_bearer_token_is_rejected(self, api_client):
        api_client.credentials(HTTP_AUTHORIZATION='Bearer no-es-un-jwt')
        assert api_client.get('/api/my-tickets/').status_code == 401


@pytest.mark.django_db
class TestRegistration:
    def test_register_creates_user_with_profile_and_sends_confirmation_email(self, api_client):
        response = api_client.post('/api/registration/', {
            'username': 'nuevo',
            'email': 'nuevo@example.com',
            'password1': PASSWORD,
            'password2': PASSWORD,
            'firstName': 'Nuevo',
            'lastName': 'Usuario',
        }, format='json')

        assert response.status_code == 201, response.data
        user = User.objects.get(username='nuevo')
        assert (user.first_name, user.last_name) == ('Nuevo', 'Usuario')
        assert user.profile.role == 'USER'

        assert len(mail.outbox) == 1
        assert mail.outbox[0].to == ['nuevo@example.com']
        assert '/api/registration/account-confirm-email/' in mail.outbox[0].body

    def test_register_requires_matching_passwords(self, api_client):
        response = api_client.post('/api/registration/', {
            'username': 'nuevo',
            'email': 'nuevo@example.com',
            'password1': PASSWORD,
            'password2': PASSWORD + 'x',
            'firstName': 'Nuevo',
            'lastName': 'Usuario',
        }, format='json')

        assert response.status_code == 400
        assert not User.objects.filter(username='nuevo').exists()
