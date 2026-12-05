import base64
import datetime
import uuid
from decimal import Decimal
from unittest import mock

import pytest

from tickets.models import Ticket
from users.models import TicketGroup


@pytest.mark.django_db
class TestTicketListAndDetail:
    def test_user_only_sees_own_tickets(self, auth_client, user, other_user, make_ticket):
        mine = make_ticket(user, company_name='Mía')
        make_ticket(other_user, company_name='Ajena')

        for url in ('/api/my-tickets/', '/api/tickets/'):
            response = auth_client.get(url)
            assert response.status_code == 200
            assert [t['uuid'] for t in response.data] == [str(mine.uuid)]

    def test_ticket_detail_by_uuid(self, auth_client, user, make_ticket):
        ticket = make_ticket(user)

        response = auth_client.get(f'/api/my-tickets/ticketdetail/{ticket.uuid}/')

        assert response.status_code == 200
        assert response.data['company_name'] == 'Mercadona S.A.'
        assert response.data['total'] == '14.95'
        assert response.data['date'] == '2025-02-14'

    def test_cannot_read_another_users_ticket(self, auth_client, other_user, make_ticket):
        ticket = make_ticket(other_user)

        response = auth_client.get(f'/api/my-tickets/ticketdetail/{ticket.uuid}/')

        assert response.status_code == 404

    def test_unknown_ticket_returns_404(self, auth_client):
        response = auth_client.get(f'/api/my-tickets/ticketdetail/{uuid.uuid4()}/')
        assert response.status_code == 404


@pytest.mark.django_db
class TestTicketUpdate:
    def test_partial_update_of_extracted_fields(self, auth_client, user, make_ticket):
        ticket = make_ticket(user, cif=None)

        response = auth_client.patch(
            f'/api/updateTicket/{ticket.uuid}/',
            {'cif': 'B35000000', 'total': '15.20'},
            format='json',
        )

        assert response.status_code == 200
        ticket.refresh_from_db()
        assert ticket.cif == 'B35000000'
        assert ticket.total == Decimal('15.20')
        assert ticket.company_name == 'Mercadona S.A.'

    def test_invalid_values_are_rejected(self, auth_client, user, make_ticket):
        ticket = make_ticket(user)

        response = auth_client.patch(
            f'/api/updateTicket/{ticket.uuid}/',
            {'date': '31/31/2025', 'total': 'mucho'},
            format='json',
        )

        assert response.status_code == 400
        assert {'date', 'total'} <= response.data.keys()

    def test_cannot_update_another_users_ticket(self, auth_client, other_user, make_ticket):
        ticket = make_ticket(other_user)

        response = auth_client.patch(
            f'/api/updateTicket/{ticket.uuid}/', {'total': '0.01'}, format='json'
        )

        assert response.status_code == 404
        ticket.refresh_from_db()
        assert ticket.total == Decimal('14.95')


@pytest.mark.django_db
class TestTicketDelete:
    def test_user_can_delete_own_ticket(self, auth_client, user, make_ticket):
        ticket = make_ticket(user)

        response = auth_client.delete(f'/api/delete/{ticket.uuid}/')

        assert response.status_code == 204
        assert not Ticket.objects.filter(pk=ticket.pk).exists()

    def test_cannot_delete_another_users_ticket(self, auth_client, other_user, make_ticket):
        ticket = make_ticket(other_user)

        response = auth_client.delete(f'/api/delete/{ticket.uuid}/')

        assert response.status_code == 404
        assert Ticket.objects.filter(pk=ticket.pk).exists()


@pytest.mark.django_db
class TestTicketUpload:
    def test_upload_stores_fields_extracted_by_ai(self, auth_client, user, ticket_image):
        extracted = {
            'company_name': 'Spar Gran Canaria',
            'cif': 'B35000000',
            'invoice_number': 'T-99',
            'total': 23.5,
            'igic': 1.54,
            'base_amount': 21.96,
            'date': datetime.date(2025, 3, 1),
        }
        with mock.patch('tickets.views.procesar_ticket_con_ia', return_value=extracted) as ai:
            response = auth_client.post('/api/tickets/', {'image': ticket_image}, format='multipart')

        assert response.status_code == 201, response.data
        ai.assert_called_once()

        ticket = Ticket.objects.get(uuid=response.data['uuid'])
        assert ticket.user == user
        assert ticket.company_name == 'Spar Gran Canaria'
        assert ticket.total == Decimal('23.50')
        assert ticket.date == datetime.date(2025, 3, 1)
        assert ticket.image.name.startswith('tickets_images/')
        assert response.data['company_name'] == 'Spar Gran Canaria'

    def test_ticket_is_saved_empty_if_ai_fails(self, auth_client, user, ticket_image):
        with mock.patch('tickets.views.procesar_ticket_con_ia', return_value=None):
            response = auth_client.post('/api/tickets/', {'image': ticket_image}, format='multipart')

        assert response.status_code == 201
        ticket = Ticket.objects.get(uuid=response.data['uuid'])
        assert ticket.company_name is None
        assert ticket.total is None
        assert ticket.image


    def test_upload_requires_an_image(self, auth_client):
        with mock.patch('tickets.views.procesar_ticket_con_ia') as ai:
            response = auth_client.post('/api/tickets/', {}, format='multipart')

        assert response.status_code == 400
        assert 'image' in response.data
        ai.assert_not_called()
        assert Ticket.objects.count() == 0

    def test_upload_accepts_base64_image_from_mobile_app(self, auth_client, user, ticket_image):
        # La app Android envía la imagen anotada como data URI en un JSON
        data_uri = 'data:image/jpeg;base64,' + base64.b64encode(ticket_image.read()).decode()

        response = auth_client.post(
            '/api/tickets/',
            {'image': data_uri, 'company_name': 'Spar', 'total': '3.20'},
            format='json',
        )

        assert response.status_code == 201, response.data
        ticket = Ticket.objects.get(uuid=response.data['uuid'])
        assert ticket.user == user
        assert ticket.company_name == 'Spar'
        assert ticket.image


@pytest.mark.django_db
class TestExpenseStatistics:
    def test_expenses_per_month_are_aggregated_for_the_requested_year(
        self, auth_client, user, other_user, make_ticket
    ):
        make_ticket(user, date=datetime.date(2025, 1, 5), total=Decimal('10.00'))
        make_ticket(user, date=datetime.date(2025, 1, 20), total=Decimal('5.50'))
        make_ticket(user, date=datetime.date(2025, 3, 2), total=Decimal('7.00'))
        make_ticket(user, date=datetime.date(2024, 1, 5), total=Decimal('99.00'))  # otro año
        make_ticket(other_user, date=datetime.date(2025, 1, 5), total=Decimal('50.00'))  # otro usuario

        response = auth_client.post('/api/getExpensesMonth/', {'year': 2025}, format='json')

        assert response.status_code == 200
        totals = {str(row['month'])[:7]: Decimal(str(row['total_spent'])) for row in response.data}
        assert totals == {'2025-01': Decimal('15.50'), '2025-03': Decimal('7.00')}

    def test_expenses_per_company(self, auth_client, user, make_ticket):
        make_ticket(user, company_name='Mercadona', total=Decimal('10.00'))
        make_ticket(user, company_name='Mercadona', total=Decimal('2.50'))
        make_ticket(user, company_name='Spar', total=Decimal('4.00'))

        response = auth_client.post('/api/getExpensesCompany/', {'year': 2025}, format='json')

        assert response.status_code == 200
        totals = {row['company_name']: Decimal(str(row['total_spent'])) for row in response.data}
        assert totals == {'Mercadona': Decimal('12.50'), 'Spar': Decimal('4.00')}


@pytest.mark.django_db
class TestSupervisorPermissions:
    @pytest.fixture
    def group(self, other_user, user):
        group = TicketGroup.objects.create(name='Equipo', supervisor=other_user)
        group.members.add(user)
        return group

    def test_only_the_supervisor_can_see_group_expenses(self, auth_client, group):
        response = auth_client.get(f'/api/getExpensesPerEmployee/{group.uuid}/')
        assert response.status_code == 403

    def test_supervisor_sees_expenses_per_employee(
        self, api_client, other_user, user, group, make_ticket
    ):
        make_ticket(user, total=Decimal('10.00'))
        make_ticket(user, total=Decimal('5.00'))
        api_client.force_authenticate(other_user)

        response = api_client.get(f'/api/getExpensesPerEmployee/{group.uuid}/')

        assert response.status_code == 200
        assert len(response.data) == 1
        assert response.data[0]['user__username'] == 'ana'
        assert Decimal(str(response.data[0]['total_gastado'])) == Decimal('15.00')

    def test_employee_expenses_require_user_and_year(self, api_client, other_user):
        api_client.force_authenticate(other_user)
        response = api_client.post('/api/getExpensesEmployeePerMonth/', {}, format='json')
        assert response.status_code == 400

    def test_cannot_see_expenses_of_someone_outside_your_groups(self, auth_client, other_user):
        response = auth_client.post(
            '/api/getExpensesEmployeePerMonth/',
            {'user_id': other_user.id, 'year': 2025},
            format='json',
        )
        assert response.status_code == 403
