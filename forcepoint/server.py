import uvicorn
import fastapi

app = fastapi.FastAPI(
    title="AEGO Forcepoint API",
    version="0.1.0",
    contact={"name": "AEGO Engineering"},
    license_info={"name": "Proprietary"},
)

if __name__ == "__main__":
    uvicorn.run("main:app", host="localhost", port=4545, reload=True)
