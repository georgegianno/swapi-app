import pytest
from unittest.mock import patch
from django.urls import reverse
from core.models import Character, Film, CharacterFilm
from rest_framework.test import APITestCase, APIRequestFactory
from rest_framework.response import Response
from rest_framework.decorators import api_view
from core.filters import validate_filters, FiltersSerializer
from core.services.swapi_client import fetch_swapi
import requests
from unittest.mock import patch, MagicMock

@pytest.mark.django_db
@patch('core.services.swapi_client.requests.get')
def test_fetch_swapi_success_first_try(mock_get):
    response = MagicMock()
    response.ok = True
    response.json.return_value = {'name': 'Tion Medon'}
    mock_get.return_value = response
    result = fetch_swapi('people', retries=1)
    assert result == {'name': 'Tion Medon'}
    assert mock_get.call_count == 1
    
@pytest.mark.django_db
@patch('core.services.swapi_client.time.sleep', return_value=None)
@patch('core.services.swapi_client.requests.get')
def test_fetch_swapi_retries_then_success(mock_get, mock_sleep):
    timeout_error = requests.Timeout()
    success_response = MagicMock()
    success_response.ok = True
    success_response.json.return_value = {'name': 'Tion Medon'}
    mock_get.side_effect = [timeout_error, timeout_error, success_response]
    result = fetch_swapi('people', retries=2)
    assert result == {'name': 'Tion Medon'}
    assert mock_get.call_count == 3
    assert mock_sleep.call_count == 2

@pytest.mark.django_db
class TestSyncDB(APITestCase):
    @patch('core.services.swapi_client.fetch_swapi')
    def test_swapi_import(self, mock_fetch):

        # Successful import
        mock_fetch.side_effect = [
            [{'name': 'Tion Medon', 'url': 'https://swapi.info/api/people/83'}],
            [],
            [],
        ]
        url = reverse('sync-db')
        response = self.client.post(url)
        assert response.status_code == 200
        assert Character._default_manager.count() == 1
        
        # Idempotency and new data
        mock_fetch.side_effect = [
            [{'name': 'Tion Medon', 'url': 'https://swapi.info/api/people/83'}, {'name': 'Some other character', 'url': 'https://swapi.info/api/people/86'}],
            [],
            [],
        ]
        url = reverse('sync-db')
        response = self.client.post(url)
        assert response.status_code == 200
        assert Character._default_manager.count() == 2
        assert Character._default_manager.get(url='https://swapi.info/api/people/83').name == 'Tion Medon'
        assert Character._default_manager.get(url='https://swapi.info/api/people/86').name == 'Some other character'
        
        # Deletes of stale objects
        mock_fetch.side_effect = [
            [{'name': 'Luke Skywalker', 'url': 'https://swapi.info/api/people/1'}],
            [],
            [],
        ]
        url = reverse('sync-db')
        response = self.client.post(url)
        assert response.status_code == 200
        assert Character._default_manager.count() == 1
        assert Character._default_manager.first().name == 'Luke Skywalker'
        
        # Relations
        mock_fetch.side_effect = [
            [{
                'name': 'Darth Vader', 'url': 'https://swapi.info/api/people/4',
                'films': [
                    'https://swapi.info/api/films/2',
                    'https://swapi.info/api/films/3',
                    'https://swapi.info/api/films/6',
                ],
            }],
            [],
            [{'title': 'Revenge of the Sith', 'url': 'https://swapi.info/api/films/6'}]
        ]
        url = reverse('sync-db')
        response = self.client.post(url)
        assert response.status_code == 200
        character = Character._default_manager.get(url='https://swapi.info/api/people/4')
        film = Film._default_manager.get(url='https://swapi.info/api/films/6')
        assert film in character.films.all()
        assert character.films.count() == 1
        
        # Display order
        mock_fetch.side_effect = [
            [{
                'name': 'Darth Vader', 'url': 'https://swapi.info/api/people/4',
                'films': [
                    'https://swapi.info/api/films/2',
                    'https://swapi.info/api/films/6',
                    'https://swapi.info/api/films/3',
                ],
            }],
            [],
            [
                {'title': 'The Empire Strikes Back', 'url': 'https://swapi.info/api/films/2'},
                {'title': 'Return of the Jedi', 'url': 'https://swapi.info/api/films/3'},
                {'title': 'Revenge of the Sith', 'url': 'https://swapi.info/api/films/6'}
            ]
        ]
        url = reverse('sync-db')
        response = self.client.post(url)
        assert response.status_code == 200
        assert Film.objects.count() == 3
        character_films = list(
            CharacterFilm._default_manager.filter(character__url='https://swapi.info/api/people/4'). \
            values_list('film__title', flat=True).order_by('display_order_character')
        )
        assert character_films == ['The Empire Strikes Back', 'Revenge of the Sith', 'Return of the Jedi']
        
        # Massive deletion of relations
        character = Character._default_manager.create(name='C-3PO', url='https://swapi.info')
        films = [Film._default_manager.create(title='Film {}'.format(i), url='https://swapi.info{}'.format(i)) for i in range(80)]
        for i, film in enumerate(films):
            CharacterFilm._default_manager.create(character=character, film=film, display_order_character=i)
        assert CharacterFilm._default_manager.filter(character=character).count() == 80
        mock_fetch.side_effect = [
            [{
                'name': 'C-3PO', 
                'url': 'https://swapi.info',
                'films': [film.url for film in films[:10]],
            }],
            [],
            [{'title': film.title, 'url': film.url} for film in films[:10]]
        ]
        url = reverse('sync-db')
        response = self.client.post(url)
        assert response.status_code == 200
        current_relations_count = CharacterFilm._default_manager.filter(character=character).count()
        assert current_relations_count == 10
        remaining_titles = list(CharacterFilm._default_manager.filter(character=character).values_list('film__title', flat=True))
        assert 'Film 0' in remaining_titles
        assert 'Film 11' not in remaining_titles
        
        # Invalid data from fetch
        mock_fetch.side_effect = [
            {'not': 'a list'},
            [],
            []
        ]
        response = self.client.post(reverse('sync-db'))
        assert response.status_code == 500
        
        # Missing url
        mock_fetch.side_effect = [
            [{
                'name': 'C-3PO', 
                'url': '',
                'films': [],
            }],
            [],
            []
        ]
        
        url = reverse('sync-db')
        response = self.client.post(url)
        assert response.status_code == 500
        
@pytest.mark.django_db
class TestCharacters(APITestCase):
    def test_search_characters(self):
        Character._default_manager.create(url='https://swapi.info/api/people/1', name='Luke Skywalker')
        url = reverse('characters-list')
        response = self.client.get(url, {'name': 'luke'})
        data = response.json()
        assert response.status_code == 200
        assert data['count'] == 1

    def test_empty_search(self):
        url = reverse('characters-list')
        response = self.client.get(url, {'name': 'qwertyuiop'})
        data = response.json()
        assert response.status_code == 200
        assert data['count'] == 0

@pytest.mark.django_db
def test_pagination(client):
    for i in range(12):
        Character._default_manager.create(url='https://swapi.info/api/people/{}'.format(i), name='Char {}'.format(i))
    url = reverse('characters-list')
    response = client.get(url, {'num_results': 5})
    data = response.json()
    assert response.status_code == 200
    assert len(data['results']) == 5
    assert data['pages'] == 3

@pytest.mark.django_db
def test_film_list(client):
    Film._default_manager.create(
        url='https://swapi.info/api/films/1', title='A New Hope')
    url = reverse('films-list')
    response = client.get(url)
    data = response.json()
    assert response.status_code == 200
    assert data['count'] == 1

@pytest.mark.django_db
def test_invalid_pagination(client):
    url = reverse('starships-list')
    response = client.get(url, {'page': 'some-page'})
    assert response.status_code == 400

@api_view(['GET'])
@validate_filters(FiltersSerializer)
def filters_test_view(request):
    return Response({'message': 'ok'})

class ValidateFiltersDecoratorTest(APITestCase):
    def setUp(self):
        self.factory = APIRequestFactory()
        self.url = '/some-url/'

    def test_valid_params(self):
        request = self.factory.get(self.url, {'name': 'Darth', 'page': 1, 'num_results': 10})
        response = filters_test_view(request)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['message'], 'ok')
        self.assertNotIn('ignored_params', response.data)

    def test_ignored_params(self):
        request = self.factory.get(self.url, {'name': 'Darth', 'qwertyuiop': '1234567890'})
        response = filters_test_view(request)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['message'], 'ok')
        self.assertIn('ignored_params', response.data)
        self.assertEqual(response.data['ignored_params'], ['qwertyuiop'])

    def test_invalid_params_type(self):
        request = self.factory.get(self.url, {'page': 'qwertyuiop', 'num_results': -1})
        response = filters_test_view(request)
        self.assertEqual(response.status_code, 400)
        self.assertIn('errors', response.data)
        self.assertIn('page', response.data['errors'])
        self.assertIn('num_results', response.data['errors'])
