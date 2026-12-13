from backend.db import db, init
from backend.payments import catalog

init()
with db() as d:
    print(catalog(d))
