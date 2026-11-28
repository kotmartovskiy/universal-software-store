import unittest

from catalog.engine.rules import Package, Platform, compare


class CompatibilityTests(unittest.TestCase):
    def test_native_requires_exact_version_arch_and_abi(self):
        p = Package("Symbian", "9.1", "armv5", "sis", abi="eabi")
        d = Platform("Symbian", "9.1", "armv5", abi="eabi")
        self.assertEqual(compare(p, d).level, "native")


    def test_numeric_version_parser_accepts_dotted_versions(self):
        p = Package("Symbian", "9.1", "armv5", "sis", abi="eabi")
        d = Platform("Symbian", "9.1", "armv5", abi="eabi")
        result = compare(p, d)
        self.assertEqual(result.level, "native")
        self.assertIn("OS version exact", result.reason)

    def test_missing_abi_prevents_native(self):
        p = Package("Symbian", "9.1", "armv5", "sis")
        d = Platform("Symbian", "9.1", "armv5")
        self.assertEqual(compare(p, d).level, "partial")

    def test_os_mismatch(self):
        r = compare(Package("DOS", "3.3", "x86", "exe"), Platform("Windows", "98", "x86"))
        self.assertEqual(r.level, "unsupported")

    def test_arch_mismatch(self):
        r = compare(Package("Linux", "6.1", "aarch64", "deb"), Platform("Linux", "6.1", "x86_64"))
        self.assertEqual(r.level, "unsupported")

    def test_os_range(self):
        p = Package("Windows", "9", "x86_64", "exe", min_os_version="7", max_os_version="11", abi="win32")
        d = Platform("Windows", "10", "x86_64", abi="win32")
        self.assertEqual(compare(p, d).level, "partial")
        self.assertIn("inside declared package range", compare(p, d).reason)

    def test_malformed_version_range_is_unknown_not_exception(self):
        p = Package("DOS", "3.x", "x86", "exe", min_os_version="3.x")
        d = Platform("DOS", "3.3", "x86")
        self.assertEqual(compare(p, d).level, "partial")
        self.assertIn("malformed", compare(p, d).reason)

    def test_ram_requirement(self):
        p = Package("DOS", "3.3", "x86", "exe", min_ram_mb=640)
        d = Platform("DOS", "3.3", "x86", memory_mb=256)
        self.assertEqual(compare(p, d).level, "unsupported")

    def test_arm_abi_and_loader_remain_conditional(self):
        p = Package("Linux", "2.6", "armv5", "deb", abi="armhf")
        d = Platform("Linux", "2.6", "aarch64", abi=None)
        r = compare(p, d)
        self.assertEqual(r.level, "partial")
        self.assertIn("loader support must be verified", r.reason)
        self.assertIn("ABI armhf is not known", r.reason)

    def test_x86_on_x64_is_conditional_not_native(self):
        p = Package("Windows", "10", "x86", "exe", abi="win32")
        d = Platform("Windows", "10", "x86_64", abi="win64")
        self.assertEqual(compare(p, d).level, "unsupported")

    def test_compatibility_tool_must_be_present(self):
        p = Package("Windows", "98", "x86", "exe", compatibility_layer="Wine")
        d = Platform("Linux", "6.1", "x86_64")
        self.assertEqual(compare(p, d).level, "unknown")
        d_with_wine = Platform("Linux", "6.1", "x86_64", available_tools=("Wine",))
        self.assertEqual(compare(p, d_with_wine).level, "assisted")

    def test_dependencies_missing_or_unknown(self):
        p = Package("Linux", "6.1", "x86_64", "deb", abi="gnu")
        d = Platform("Linux", "6.1", "x86_64", abi="gnu")
        self.assertEqual(compare(p, d, ("missing",)).level, "unsupported")
        self.assertEqual(compare(p, d, ("unknown",)).level, "partial")
        self.assertEqual(compare(p, d, ("confirmed",)).level, "partial")


if __name__ == "__main__":
    unittest.main()
