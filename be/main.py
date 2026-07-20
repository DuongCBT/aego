import uvicorn

from app.factory import create_app

app = create_app()

if __name__ == "__main__":
    uvicorn.run("main:app", host="localhost", port=4545, reload=True)
