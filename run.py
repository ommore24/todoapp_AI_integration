
# Entry point for the TaskFlow Flask application

from app import create_app

app = create_app()

if __name__ == '__main__':
    # Development server for local testing only
    app.run(
        host='0.0.0.0',
        port=5000,
        debug=app.config.get('DEBUG', True)
    )
