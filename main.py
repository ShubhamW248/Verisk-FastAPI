from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.utils import get_openapi
from database import init_db
from routes import auth, users, members, categories, books, borrowings, reservations, fines

app = FastAPI(
    title="Library Management System",
    description="A robust API for managing library books, members, and borrowing operations",
    version="1.0.0"
)

# Add OpenAPI security scheme for JWT
def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema
    openapi_schema = get_openapi(
        title="Library Management System",
        version="1.0.0",
        description="A robust API for managing library books, members, and borrowing operations",
        routes=app.routes,
    )
    openapi_schema["components"]["securitySchemes"] = {
        "Bearer": {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT",
        }
    }
    openapi_schema["security"] = [{"Bearer": []}]
    app.openapi_schema = openapi_schema
    return app.openapi_schema

app.openapi = custom_openapi

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Initialize database on startup
@app.on_event("startup")
def startup():
    init_db()


# Register routers
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(members.router)
app.include_router(categories.router)
app.include_router(books.router)
app.include_router(borrowings.router)
app.include_router(reservations.router)
app.include_router(fines.router)


@app.get("/", tags=["Health"])
def health():
    """
    Health check endpoint
    """
    return {"status": "Library API is running"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
