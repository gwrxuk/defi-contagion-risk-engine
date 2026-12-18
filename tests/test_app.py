from streamlit.testing.v1 import AppTest


def test_dashboard():
    app = AppTest.from_file("app.py", default_timeout=40).run()
    assert not app.exception
    assert app.metric[0].value == "4,075 USDC"
    app.sidebar.selectbox[0].set_value("2025-10-03").run()
    assert not app.exception and app.metric[0].value == "320 USDC"
    app.radio[0].set_value("OFFLINE FIXTURE").run()
    assert app.metric[5].value == "$1,900,000"
    app.slider[3].set_value(100.0).run()
    assert not app.exception and app.metric[5].value == "$0"
    app.radio[0].set_value("LIVE SNAPSHOT").run()
    assert not app.exception
