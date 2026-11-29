"""Application entry point for the Study Management System scaffold."""
from flask import Flask, render_template


def create_app():
    app = Flask(__name__)

    @app.get('/')
    def health_page():
        return render_template("health.html")

    @app.get('/health')
    def health_check():
        return {"status": "running"}, 200

    return app


if __name__ == "__main__":
    application = create_app()
    application.run(debug=True)
