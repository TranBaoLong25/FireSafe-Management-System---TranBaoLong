from firesafe_common import Database

from app.core.config import settings

db = Database(settings.database_url)
