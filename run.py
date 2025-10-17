import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'app'))

from main import app
import uvicorn

if __name__ == "__main__":
    print("Starting server on http://localhost:8000")
    uvicorn.run(app, host="127.0.0.1", port=8000)