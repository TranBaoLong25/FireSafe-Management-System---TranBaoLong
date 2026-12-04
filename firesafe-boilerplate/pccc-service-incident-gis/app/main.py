from firesafe_common import create_app

from app.core.database import db
from app.routers import findings, incidents, violations

app = create_app(title="pccc-service-incident-gis", db=db,
                 routers=[findings.router, violations.router, incidents.router])
