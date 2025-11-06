# api/index.py
from mangum import Mangum
from app.main import app

# Wrap FastAPI with Mangum for serverless compatibility
handler = Mangum(app, lifespan="off")