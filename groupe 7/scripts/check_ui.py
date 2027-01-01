"""Test avec la vraie API sur une instance de validation."""

import os
from pathlib import Path

from dotenv import load_dotenv
from streamlit.testing.v1 import AppTest

load_dotenv(Path(".env"))
os.environ.setdefault("ENERGICAST_API_URL", "http://127.0.0.1:8001")
ui = AppTest.from_file(str(Path("frontend/app.py").resolve()), default_timeout=90).run()


def verify():
    assert not ui.exception and not ui.error, (list(ui.exception), list(ui.error))
    print(ui.title[0].value, [item.value for item in ui.metric])


verify()
for name in ["Prévisions", "Évaluation", "Surveillance"]:
    ui.radio[0].set_value(name).run()
    if name == "Prévisions":
        ui.button[0].click().run()
        assert ui.metric and ui.subheader
    verify()
