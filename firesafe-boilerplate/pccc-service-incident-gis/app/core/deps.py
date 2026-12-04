from firesafe_common import Auth

from app.core.config import settings

auth = Auth(settings.jwt_secret)
