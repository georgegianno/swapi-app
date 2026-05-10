from functools import wraps
from rest_framework.response import Response
from core.exceptions import SWAPITimeoutError, SWAPIConnectionError, SWAPIResponseError

# This handler raises exception for SWAPI connectivity related errors
def handle_swapi_errors(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except SWAPITimeoutError as error:
            return Response({'status':'error', 'message':'SWAPI timed out', 'error': str(error)[:4000]}, status=504)
        except SWAPIConnectionError as error:
            return Response({'status':'error','message':'Failed to connect to SWAPI', 'error': str(error)[:4000]}, status=503)
        except SWAPIResponseError as error:
            return Response({'status':'error','message':'Invalid response from SWAPI', 'error': str(error)[:4000]}, status=502)
    return wrapper