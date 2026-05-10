from core.models import Character, Starship, Film
from core.services.handlers import handle_swapi_errors
from core.services.sync_service import import_db
from core.helpers import filter_and_paginate_response
from core.filters import validate_filters
from rest_framework.decorators import api_view
from rest_framework.response import Response
from core.filters import FiltersSerializer
from core.exceptions import SWAPIDataFetchError
from core.helpers import count_objects

@api_view(['POST'])
@handle_swapi_errors
def sync_db(request):
    try:
        results = import_db()
    except SWAPIDataFetchError as error:
        return Response(
            {
                'status': 'error',
                'message': 'Invalid SWAPI dataset',
                'error': str(error)[:4000]
            },
            status=500
        )
    summary = {'errors': results.errors, 'warnings': results.warnings} 
    database_state = count_objects()
      
    return Response(
        {
            'status': 'success',
            'import_log': summary,
            'database_state': database_state
        },
        status=200
    )
        
# Query map maps the query params to field names, in case the exposed params differ from model names. Only the values of query map will be used in queries. Params page, num_results 
# or others are handled seaparately as filters.
@api_view(['GET'])
@validate_filters(FiltersSerializer)
def characters_list(request):
    return filter_and_paginate_response(request=request, qs=Character._default_manager.all(), query_map={'name': 'name'})

@api_view(['GET'])
@validate_filters(FiltersSerializer)
def starships_list(request):
    return filter_and_paginate_response(request=request, qs=Starship._default_manager.all(), query_map={'name': 'name'})

@api_view(['GET'])
@validate_filters(FiltersSerializer)
def films_list(request):
    return filter_and_paginate_response(request=request, qs=Film._default_manager.all(), query_map={'name': 'title'})

@api_view(['GET'])
def api_home(request):
    return Response({
        'message': 'SWAPI API is running',
        'endpoints': {
            'schema': '/api/schema/',
            'characters': '/api/characters/',
            'films': '/api/films/',
            'starships': '/api/starships/',
            'sync': '/api/sync-db/'
        },
        'filters': {
            'name': 'Filter characters, films and starships with this param',
            'page': 'Page number for pagination',
            'num_results': 'Number of results per page',
        }
    })