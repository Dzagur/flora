import os
import subprocess
import sys
import threading
import webbrowser
from pathlib import Path

try:
    import django
    import PIL
    import simple_history
    import import_export
    import openpyxl
    import faker
except ImportError:
    subprocess.check_call([sys.executable, '-m', 'pip', 'install', 'django', 'pillow', 'django-simple-history', 'django-import-export[xlsx]', 'faker'])
    sys.exit(subprocess.call([sys.executable] + sys.argv))

from django.core.management import execute_from_command_line

os.chdir(Path(__file__).parent)
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'flora.settings')
if len(sys.argv) == 1:
    db = Path('db.sqlite3')
    empty = not db.exists() or db.stat().st_size == 0
    execute_from_command_line(['manage.py', 'makemigrations', 'shop'])
    execute_from_command_line(['manage.py', 'migrate'])
    if empty:
        execute_from_command_line(['manage.py', 'loaddata', 'demo'])
        execute_from_command_line(['manage.py', 'populate_history', '--auto'])
        execute_from_command_line(['manage.py', 'fill_db'])
    sys.argv += ['runserver', '8004']
    threading.Timer(3, webbrowser.open, ['http://127.0.0.1:8004/']).start()
execute_from_command_line(sys.argv)
