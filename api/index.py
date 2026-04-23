import sys
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root))

# Import the WSGI application
from smartlab_project.wsgi import application

# Vercel expects a variable named 'app'
app = application