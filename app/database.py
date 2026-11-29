
# Database setup for TaskFlow

from flask import current_app, g
import MySQLdb
from MySQLdb.cursors import DictCursor


def get_db():
    """Get a database connection for the current request."""

    if 'db' not in g:
        try:
            g.db = MySQLdb.connect(
                host=current_app.config['MYSQL_HOST'],
                port=current_app.config['MYSQL_PORT'],
                user=current_app.config['MYSQL_USER'],
                passwd=current_app.config['MYSQL_PASSWORD'],
                db=current_app.config['MYSQL_DB'],
                cursorclass=DictCursor,
                charset='utf8mb4',
                autocommit=True,
            )

        except MySQLdb.Error as e:
            current_app.logger.exception("Database connection failed")
            raise RuntimeError("Database connection error") from e

    return g.db


def init_db(app):
    """Close the database connection after each request."""

    @app.teardown_appcontext
    def close_db(exc):
        db = g.pop('db', None)

        if db is not None:
            db.close()

    return None
