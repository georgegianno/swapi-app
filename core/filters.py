from rest_framework import serializers
from .models import *
from functools import wraps
from rest_framework.response import Response

# This function validates the user input against the serializer class. The response is updated with the params that might have been ignored. Bad request is raised for invalid data.
# The accepted params of the API so far, are the fields of the serializer.
class FiltersSerializer(serializers.Serializer):
    name = serializers.CharField(required=False, max_length=255)
    page = serializers.IntegerField(required=False, min_value=1)
    num_results = serializers.IntegerField(required=False, min_value=1) 
    
def validate_filters(serializer_class):
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            
            accepted_params = serializer_class().get_fields().keys()
            ignored_params = [q for q in request.GET if q not in accepted_params]
                
            serializer = serializer_class(data=request.GET)
            if not serializer.is_valid():
                return Response({'errors': serializer.errors}, status=400)
             
            response = view_func(request, *args, **kwargs)
            
            if isinstance(response, Response) and ignored_params:
                data = dict(response.data)
                data['ignored_params'] = ignored_params
                response.data = data
            return response
        return _wrapped_view
    return decorator