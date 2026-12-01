# SPDX-License-Identifier: GPL-3.0-or-later
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from textwrap import dedent

from testing_evidence import count_gtest, count_playwright, count_python, count_vitest


class TestingEvidenceTests(unittest.TestCase):
    def setUp(self) -> None:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.generator = Path(__file__).with_name("testing_evidence.py")

    def write(self, path: str, source: str) -> Path:
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(dedent(source), encoding="utf-8")
        return target

    def test_python_counts_pytest_and_unittest_definitions(self) -> None:
        test_file = self.write(
            "scripts/test_example.py",
            """
            import unittest as ut
            import pytest

            @pytest.mark.parametrize('item', [1, 2])
            async def test_function(item):
                def test_nested():
                    pass

            class TestGroup:
                def test_method(self):
                    pass

            class Example(ut.TestCase):
                @ut.skip('skipped case')
                def test_skipped(self):
                    pass

            class Helper:
                def test_ignored(self):
                    pass

            snippet = "def test_in_a_string(): pass"
            """,
        )
        self.assertEqual(count_python(test_file), 3)

    def test_gtest_counts_definitions_and_comparisons(self) -> None:
        test_file = self.write(
            "sim/tests/gpu/example.cpp",
            """
            TEST(Engine, Smoke) {}
            TEST_F /* fixture */ (Cuda,
                  MatchesCpuOnFixture) {}
            TEST_P(Cuda, ScenarioWind) {}
            TEST_F(Cuda, IsDeterministic) {}
            INSTANTIATE_TEST_SUITE_P(Devices, Cuda, Choices());
            // TEST(Engine, Ignore) {}
            /* TEST_F(Cuda, Ignore) {} */
            const char* text = R"demo(
            TEST(Engine, Ignore) {}
            )demo";
            """,
        )
        self.assertEqual(count_gtest(test_file), (4, 2))

    def test_vitest_counts_parameterized_calls_once(self) -> None:
        test_file = self.write(
            "web/src/example.test.tsx",
            """
            describe('group', () => {
              it('renders', () => expect(1).toBe(1));
              it.each([1, 2])('example %s', () => {});
              test.skip('skipped', () => {});
              test.todo('later');
              helper.test('other call', () => {});
              const text = "it('string', () => {})";
              // test('comment', () => {});
            });
            """,
        )
        self.assertEqual(count_vitest(test_file), 4)

    def test_playwright_counts_axe_tests_across_mixed_files(self) -> None:
        test_file = self.write(
            "web/e2e/example.e2e.ts",
            r"""
            import AxeBuilder from '@axe-core/playwright';

            async function audit(page: Page): Promise<void> {
              await new AxeBuilder({ page }).analyze();
            }

            for (const lang of ['bg', 'en']) {
              test(`scan ${lang}`, async ({ page }) => {
                test.skip(condition, 'reason');
                await audit(page);
                await audit(page);
              });
            }
            test('inline scan', async ({ page }) => new AxeBuilder({ page }).analyze());
            test('navigation', async ({ page }) => {
              const text = 'AxeBuilder(); audit(page)';
              await expect(page).toHaveTitle(/\(title\)/);
            });
            """,
        )
        self.assertEqual(count_playwright(test_file), (3, 2))

    def test_check_fails_on_edited_page(self) -> None:
        generator = self.write("scripts/docs/testing_evidence.py", "")
        shutil.copyfile(self.generator, generator)
        self.write(
            ".github/workflows/ci.yml",
            """
            jobs:
              repo-checks:
                steps:
                  - name: Detect available modules
                  - name: SPDX license headers
              sim:
                steps:
                  - name: Configure and build
            """,
        )
        page = self.write("docs/testing.md", "stale contents\n")
        command = [sys.executable, str(generator)]

        generated = subprocess.run(
            command, cwd=self.root, capture_output=True, text=True, check=False
        )
        self.assertEqual(generated.returncode, 0, generated.stderr)
        original = page.read_bytes()
        self.assertIn(b"| Repository checks (CI steps) | 1 |", original)
        fresh = subprocess.run(
            [*command, "--check"],
            cwd=self.root,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(fresh.returncode, 0, fresh.stderr)

        page.write_bytes(original + b"edited\n")
        stale = subprocess.run(
            [*command, "--check"],
            cwd=self.root,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(stale.returncode, 1, stale.stderr)
        self.assertIn("python scripts/docs/testing_evidence.py", stale.stderr)
        self.assertEqual(page.read_bytes(), original + b"edited\n")
