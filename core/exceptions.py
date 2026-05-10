# Some custom exception classes.

class SWAPIConnectionError(Exception):
    pass

class SWAPITimeoutError(Exception):
    pass

class SWAPIResponseError(Exception):
    pass

class SWAPIDataFetchError(Exception):
    pass
