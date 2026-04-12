import unittest


class PackageImportTests(unittest.TestCase):
    def test_import_mrta_without_optional_solver_dependencies(self) -> None:
        import mrta

        self.assertTrue(hasattr(mrta, "__all__"))


if __name__ == "__main__":
    unittest.main()
