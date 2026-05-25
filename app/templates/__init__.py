from fastapi.templating import Jinja2Templates
import os

# Get the absolute path to the templates directory
templates_path = os.path.dirname(os.path.abspath(__file__))
templates = Jinja2Templates(directory=templates_path)
