import sys
from urllib.request import Request, urlopen

from backend import db

db.init()
if sys.argv[1:] == ["seed"]:
    request = Request(
        "http://127.0.0.1:5173/api/action/seed",
        data=b"{}",
        headers={"Content-Type": "application/json", "X-Token": db.operator},
    )
    print(urlopen(request).read().decode())
else:
    print("Private local operator link (keep out of recordings):")
    print(
        f"http://127.0.0.1:{5188 if '--hackathon' in sys.argv else 5173}/#"
        + db.operator
    )
