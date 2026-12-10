"""One command offline launch: python run.py  (from the backend folder). Opens on http://127.0.0.1:8080"""
import os
from prism.app import create_app
if __name__ == "__main__":
    app = create_app()
    app.run(host=os.environ.get("PRISM_HOST", "127.0.0.1"), port=int(os.environ.get("PRISM_PORT", "8080")), threaded=True)
