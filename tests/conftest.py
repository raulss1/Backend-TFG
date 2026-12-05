import datetime
import io
from decimal import Decimal

import pytest
from allauth.account.models import EmailAddress
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image
from rest_framework.test import APIClient

from tickets.models import Ticket

User = get_user_model()

PASSWORD = 'Sup3r-Secreta!'


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def make_user(db):
    def _make_user(username='ana', email=None, verified=True, **extra):
        email = email or f'{username}@example.com'
        user = User.objects.create_user(
            username=username, email=email, password=PASSWORD, **extra
        )
        EmailAddress.objects.create(user=user, email=email, verified=verified, primary=True)
        return user

    return _make_user


@pytest.fixture
def user(make_user):
    return make_user('ana', first_name='Ana', last_name='Pérez')


@pytest.fixture
def other_user(make_user):
    return make_user('luis')


@pytest.fixture
def auth_client(api_client, user):
    api_client.force_authenticate(user=user)
    return api_client


@pytest.fixture
def make_ticket(db):
    def _make_ticket(user, **fields):
        defaults = {
            'company_name': 'Mercadona S.A.',
            'cif': 'A46103834',
            'invoice_number': 'F-0001',
            'date': datetime.date(2025, 2, 14),
            'total': Decimal('14.95'),
            'igic': Decimal('0.98'),
            'base_amount': Decimal('13.97'),
        }
        defaults.update(fields)
        return Ticket.objects.create(user=user, **defaults)

    return _make_ticket


@pytest.fixture
def ticket_image():
    buffer = io.BytesIO()
    Image.new('RGB', (20, 30), color='white').save(buffer, format='JPEG')
    return SimpleUploadedFile('ticket.jpg', buffer.getvalue(), content_type='image/jpeg')
