from pathlib import Path
import unittest
from unittest.mock import patch
from streamlit.testing.v1 import AppTest
from test_receiver import snapshot

class DashboardTest(unittest.TestCase):
    def test_navigation(self):
        at = AppTest.from_file(str(Path(__file__).with_name("app.py")),default_timeout=20).run()
        self.assertFalse(at.exception)
        for page in at.sidebar.radio[0].options:
            at.sidebar.radio[0].set_value(page).run()
            self.assertFalse(at.exception,page)

    def test_live_pages(self):
        data=snapshot()
        row=dict(record_id=1,boot="fixture",sample_id=7,timestamp="test UTC",source="live_rover",
                 status="Unclassified",latitude=13.,longitude=77.,**data["spectral_data"])
        def api(route):
            if route=="rover/status":
                return dict(connected=True,result="saved",last_seen="test UTC",telemetry=data)
            return [row]
        with patch("live_ui.get",side_effect=api):
            at = AppTest.from_file(str(Path(__file__).with_name("app.py")),default_timeout=20).run()
            at.sidebar.selectbox[0].set_value("Live rover").run()
            for page in at.sidebar.radio[0].options:
                at.sidebar.radio[0].set_value(page).run()
                self.assertFalse(at.exception,page)
                if page=="History":
                    self.assertEqual(at.dataframe[0].value.iloc[0]["415"],777)
