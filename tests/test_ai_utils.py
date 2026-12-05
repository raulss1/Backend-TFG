"""Tests de la limpieza de datos devueltos por el modelo LayoutLMv3."""
import base64
import datetime
from unittest import mock

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from tickets import utils


class TestLimpiarTextoGeneral:
    @pytest.mark.parametrize('raw, expected', [
        ('CIF: B-1234', 'B-1234'),
        ('Factura: F-0001', 'F-0001'),
        ('nº 123', '123'),
        ('  Mercadona  ', 'Mercadona'),
    ])
    def test_removes_common_prefixes_and_whitespace(self, raw, expected):
        assert utils.limpiar_texto_general(raw) == expected

    @pytest.mark.parametrize('empty', [None, ''])
    def test_empty_values_return_none(self, empty):
        assert utils.limpiar_texto_general(empty) is None


class TestLimpiarNumero:
    @pytest.mark.parametrize('raw, expected', [
        ('Total: 14,95 €', 14.95),
        ('14.95', 14.95),
        ('1.234,56', 1234.56),
        ('IGIC 0,98', 0.98),
        (12, 12.0),
    ])
    def test_parses_spanish_and_english_formats(self, raw, expected):
        assert utils.limpiar_numero(raw) == pytest.approx(expected)

    @pytest.mark.parametrize('raw', [None, '', 'sin importe'])
    def test_unparseable_values_return_none(self, raw):
        assert utils.limpiar_numero(raw) is None


class TestLimpiarFecha:
    @pytest.mark.parametrize('raw, expected', [
        ('14/02/2025', datetime.date(2025, 2, 14)),
        ('14-02-25', datetime.date(2025, 2, 14)),
        ('Fecha: 1.3.2025', datetime.date(2025, 3, 1)),
        ('14/02/2519:00', datetime.date(2025, 2, 14)),  # fecha pegada a la hora
    ])
    def test_extracts_dates(self, raw, expected):
        assert utils.limpiar_fecha(raw) == expected

    @pytest.mark.parametrize('raw', [None, '', 'sin fecha', '31/02/2025'])
    def test_invalid_dates_return_none(self, raw):
        assert utils.limpiar_fecha(raw) is None


class TestProcesarTicketConIA:
    def _image(self):
        return SimpleUploadedFile('ticket.jpg', b'fake-bytes', content_type='image/jpeg')

    def test_maps_and_cleans_ai_response(self):
        annotated = base64.b64encode(b'annotated-bytes').decode()
        ai_response = mock.Mock(status_code=200)
        ai_response.json.return_value = {
            'data': {
                'company': 'Mercadona S.A.',
                'cif': 'CIF: A46103834',
                'invoice_number': 'Factura: F-1',
                'total': 'Total: 14,95',
                'igic': '0,98',
                'base_amount': '13,97',
                'date': '14/02/2025',
            },
            'annotated_image': annotated,
        }

        with mock.patch.object(utils.requests, 'post', return_value=ai_response) as post:
            result = utils.procesar_ticket_con_ia(self._image())

        post.assert_called_once()
        assert post.call_args.args[0] == utils.AI_SERVICE_URL
        assert 'file' in post.call_args.kwargs['files']

        assert result['company_name'] == 'Mercadona S.A.'
        assert result['cif'] == 'A46103834'
        assert result['invoice_number'] == 'F-1'
        assert result['total'] == pytest.approx(14.95)
        assert result['igic'] == pytest.approx(0.98)
        assert result['base_amount'] == pytest.approx(13.97)
        assert result['date'] == datetime.date(2025, 2, 14)
        assert result['image'].read() == b'annotated-bytes'

    def test_returns_none_when_ai_service_errors(self):
        with mock.patch.object(utils.requests, 'post', return_value=mock.Mock(status_code=500)):
            assert utils.procesar_ticket_con_ia(self._image()) is None

    def test_returns_none_when_ai_service_is_unreachable(self):
        with mock.patch.object(utils.requests, 'post', side_effect=ConnectionError('down')):
            assert utils.procesar_ticket_con_ia(self._image()) is None
