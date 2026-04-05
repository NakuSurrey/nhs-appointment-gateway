"""
Rate limiting — blocks users who send too many requests too fast.

This prevents:
    → brute force attacks on the login endpoint
    → denial-of-service (DoS) by flooding the API with requests
    → scraping of patient data by making thousands of queries

Using the slowapi library which wraps the standard rate-limiting algorithm (token bucket).

The flow:
    Step 1 → a request arrives at the API
    Step 2 → slowapi checks the client's IP address
    Step 3 → if the client has exceeded the limit (e.g. 30 requests per minute), return 429
    Step 4 → if under the limit, allow the request through
"""

from slowapi import Limiter
from slowapi.util import get_remote_address

# creating the limiter instance
# key_func tells it how to identify each client — using their IP address
# default_limits sets a global limit for all endpoints unless overridden
limiter = Limiter(
    key_func=get_remote_address,
    default_limits=["30/minute"],
)
