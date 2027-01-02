from firesafe_common import create_app

from app.core.database import db
from app.routers import audit, auth, catalogs, config, rbac, units, users

app = create_app(title="pccc-service-auth", db=db,
                 routers=[auth.router, users.router, units.router, rbac.router, catalogs.router, audit.router,
                          config.router])
