# middleware.py
from django.http import HttpResponse
from django.shortcuts import render
import logging

logger = logging.getLogger(__name__)

class GlobalExceptionMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        try:
            return self.get_response(request)
        except Exception as e:
            logger.error(f"Unhandled error: {e}", exc_info=True)
            return render(request, "errors/error.html", status=500)
# In your_app/middleware.py
import os

class YourMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
        # This runs ONCE when the server starts/reloads
        print("--- [MIDDLEWARE INIT] GOOGLE_KEY:", os.getenv("SOCIAL_AUTH_GOOGLE_OAUTH2_KEY"))

    def __call__(self, request):
        # This runs for EVERY request
        print("--- [MIDDLEWARE CALL] GOOGLE_KEY:", os.getenv("SOCIAL_AUTH_GOOGLE_OAUTH2_KEY"))

        response = self.get_response(request)
        return response