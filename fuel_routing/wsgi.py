"""
WSGI config for fuel_routing project.
"""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'fuel_routing.settings')

application = get_wsgi_application()
