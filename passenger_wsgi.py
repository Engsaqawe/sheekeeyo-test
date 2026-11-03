"""Namecheap cPanel Python App entry point: passenger_wsgi.py / application."""
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
os.chdir(ROOT)
os.environ.setdefault('APP_ENV', 'production')

from app import create_app

application = create_app()
