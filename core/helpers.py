from django.core.paginator import Paginator
from rest_framework.response import Response
from django.db.models import Q
from django.apps import apps

def count_objects():
    return {model.__name__:  model._default_manager.count() for model in apps.get_models() if model.__module__ == 'core.models'}

# Filters a qs with 'icontains' lookup. Requires the expected request params to be mapped to the related fields and allows & or | filtering.
def filter_icontains(request, qs, query_map={}, operator='and'):
    query = Q()
    if not isinstance(query_map, dict):
        return qs

    for param, field in query_map.items():
        value = request.GET.get(param, None)
        if value is not None:
            if len(value) > 100:
                return qs
            if operator == 'or':
                query |= Q(**{'{}__icontains'.format(field): str(value)})
            else:
                query &= Q(**{'{}__icontains'.format(field): str(value)})
    qs = qs.filter(query)
    return qs
    
def paginate_qs(request, qs):
    page_num = request.GET.get('page', 1) 
    num_results = request.GET.get('num_results', 10)
    if not str(page_num).isdigit():
        page_num = 1
    if not str(num_results).isdigit():
        num_results = 10
    paginator = Paginator(qs, int(num_results))
    return paginator, page_num
    
# Standard response for lists.
def paginated_response(paginator, page_num):
    page_obj = paginator.get_page(page_num).object_list
    results = list(page_obj.values())
    return Response({
        'results': results,
        'page': page_num,
        'pages': paginator.num_pages,
        'count': paginator.count
    })
    
def filter_and_paginate_response(request, qs, query_map={}, order_by=None):
    qs = filter_icontains(request, qs, query_map)
    if order_by:
        qs = qs.order_by(order_by)
    paginator, page_num =  paginate_qs(request, qs)
    return paginated_response(paginator, page_num)