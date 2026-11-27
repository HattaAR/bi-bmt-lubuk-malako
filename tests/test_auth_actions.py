import unittest
from unittest.mock import patch

from src.auth.actions import read_upload_history, read_executive_kpis, validate_local_sources, read_monitoring, read_concentration, read_concentration_analysis, read_marketing_portfolio,read_historical,read_simulation_context,read_history_trends
from src.auth.service import Principal
from src.auth.session import AccessDenied, establish_session


class ProtectedActionTests(unittest.TestCase):
    def test_every_action_rechecks_role_before_opening_data_or_files(self):
        for action, role in ((read_upload_history, "executive"),
                             (read_executive_kpis, "admin"), (read_monitoring,"admin"), (read_concentration,"admin"), (read_concentration_analysis,"admin"), (read_marketing_portfolio,"admin"), (read_historical,'admin'),(read_simulation_context,'admin'),(read_history_trends,'admin'),(validate_local_sources, "executive")):
            state = {}
            actor = Principal(1, "synthetic", "Pengguna sintetis", frozenset({role}))
            establish_session(state, actor)
            with patch("src.auth.service.get_connection") as connection, \
                    patch("src.auth.actions.require_role", side_effect=AccessDenied):
                with self.assertRaises(AccessDenied):
                    action(state)
                connection.assert_not_called()


if __name__ == "__main__":
    unittest.main()
