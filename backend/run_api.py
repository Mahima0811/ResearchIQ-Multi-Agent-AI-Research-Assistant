import uvicorn


if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host="127.0.0.1",
        port=8765,
        app_dir=r"C:\Users\HP\OneDrive\Documents\AI_Research\backend",
    )

