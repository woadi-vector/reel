"""Launch the gallery UI. Run:  python runreel.py ui.serve"""
import uvicorn

if __name__ == "__main__":
    print("Reel gallery → http://localhost:8000\n")
    uvicorn.run("ui.server:app", host="127.0.0.1", port=8000, reload=False)
