import httpx

ANALYZER_ERRORS = (httpx.HTTPError, ValueError, KeyError, TypeError)
