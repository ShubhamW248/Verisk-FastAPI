from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from database import init_db
from routes import auth, users, members, categories, books, borrowings, reservations, fines

app = FastAPI(
    title="Library Management System",
    description="A robust API for managing library books, members, and borrowing operations",
    version="1.0.0"
)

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
