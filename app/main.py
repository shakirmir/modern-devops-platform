
from fastapi import FastAPI
from prometheus_client import make_asgi_app

app = FastAPI(
    title="Modern DevOps Platform API",
    version="1.0.0"
)

app.mount("/metrics", make_asgi_app())

@app.get("/")
def home():
    return {
        "application": "modern-devops-platform",
        "message": "Application is running",
        "version": "1.0.0"
    }

@app.get("/health")
def health():
    return {
        "status": "healthy"
    }

@app.get("/api/v1/devops")
def devops_info():
    return {
        "platform": "Modern Enterprise DevOps",
        "ci": "GitHub Actions",
        "container": "Docker",
        "clouds": ["Azure", "AWS"]
    }
