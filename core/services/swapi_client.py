import requests
from django.conf import settings
import time
from core.exceptions import SWAPITimeoutError, SWAPIConnectionError, SWAPIResponseError, SWAPIDataFetchError

# The main function that fetches data from swapi. If no http method is provided, defaults to 'get'. Some basic errors are handled.
def fetch_swapi(resource, **kwargs):
    http_method = kwargs.pop('http_method', 'get')
    timeout = kwargs.pop('timeout', settings.SWAPI_TIMEOUT)
    retries = kwargs.pop('retries', settings.SWAPI_RETRIES)
    backoff = kwargs.pop('backoff', settings.SWAPI_BACKOFF)
    request_func = getattr(requests, http_method.lower(), None)
    if not request_func:
        raise ValueError('Invalid HTTP method: {}'.format(http_method))
    base_url = settings.BASE_SWAPI_URL.rstrip('/')
    url = '{}/{}'.format(base_url, resource.lstrip('/'))
    return swapi_request(url, request_func, timeout, retries, backoff)

# Retries the request if failed 
def swapi_request(url, request_func, timeout, retries, backoff):
    attempts = retries + 1
    last_error = None
    for attempt in range(attempts):
        try:
            response = request_func(url, timeout=timeout)
        except requests.Timeout:
            last_error = SWAPITimeoutError('SWAPI timed out: {}'.format(url))
        except requests.RequestException as error:
            last_error = SWAPIConnectionError('Failed to connect to SWAPI: {}'.format(str(error)[:4000]))
        else:
            if not response.ok:
                last_error = SWAPIResponseError('Response status {}: - {}'.format(response.status_code, response.text[:2000]))
            else:
                try:
                    return response.json()
                except ValueError as e:
                    raise SWAPIResponseError('Invalid JSON from SWAPI: {}'.format(str(e)[:2000]))
        if attempt < attempts - 1:
            time.sleep(backoff * (attempt + 1))
    if last_error:
        raise last_error
    raise SWAPIDataFetchError('Unknown SWAPI failure')