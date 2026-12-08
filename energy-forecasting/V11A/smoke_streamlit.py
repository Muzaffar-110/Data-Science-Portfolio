"""Run with the dashboard dependency installed: python smoke_streamlit.py."""
from pathlib import Path
from streamlit.testing.v1 import AppTest

app = AppTest.from_file(str(Path(__file__).with_name("dashboard.py"))).run(timeout=60)
assert not app.exception
assert len(app.selectbox[0].options)==10
app.selectbox[0].select("lear-both").run()
app.radio[0].set_value("hour").run()
assert not app.exception and len(app.dataframe[0].value)==24
