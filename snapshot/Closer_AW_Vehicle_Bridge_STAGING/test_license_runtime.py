import unittest
from unittest.mock import Mock
from license_runtime import launch, require_license
class RuntimeTests(unittest.TestCase):
    def test_unprovisioned(self):
        with self.assertRaises(ValueError): require_license()
    def test_denied(self):
        root, create, report = Mock(), Mock(), Mock()
        self.assertFalse(launch(root,create,report,Mock(side_effect=ValueError())))
        create.assert_not_called(); root.destroy.assert_called_once()
    def test_valid(self):
        root, create = Mock(), Mock()
        self.assertTrue(launch(root,create,Mock(),Mock()))
        create.assert_called_once_with(root); root.deiconify.assert_called_once()
    def test_expiry(self):
        root=Mock(); root.mainloop.side_effect=lambda: root.after.call_args.args[1]()
        launch(root,Mock(),Mock(),Mock(side_effect=[{},ValueError()]))
        root.destroy.assert_called_once()
