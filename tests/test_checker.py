import subprocess
import sys
import unittest
from pathlib import Path

from cobertura_report_check.cli import parse_report, percent


def report(body, attrs=''):
    return ('<coverage ' + attrs + '>' + body + '</coverage>').encode()


def line(number='1', hits='1'):
    return '<line {} {}/>'.format('number="' + number + '"' if number is not None else '',
                                  'hits="' + hits + '"' if hits is not None else '')


def cls(body, filename='a.py'):
    return '<class {}>{}</class>'.format('filename="' + filename + '"' if filename is not None else '', body)


def run_cli(*paths):
    return subprocess.run([sys.executable, '-B', '-m', 'cobertura_report_check', *paths],
                          capture_output=True, text=True)


class CheckerTests(unittest.TestCase):
    def assert_invalid(self, data):
        with self.assertRaises(ValueError):
            parse_report(data)

    def assert_skipped(self, number, hits):
        self.assertEqual(parse_report(report(cls(line(number, hits)))), ({}, 1))

    def test_not_well_formed_xml(self): self.assert_invalid(b'<coverage>')
    def test_root_not_coverage(self): self.assert_invalid(b'<report/>')
    def test_namespaced_root_rejected(self): self.assert_invalid(b'<coverage xmlns="urn:test"/>')
    def test_doctype_rejected(self): self.assert_invalid(b'<!DoCtYpE coverage><coverage/>')
    def test_entity_declaration_rejected(self): self.assert_invalid(b'<!-- <!EnTiTy x> --><coverage/>')
    def test_file_over_1000000_bytes_rejected(self): self.assert_invalid(b' ' * 1000001)
    def test_missing_path_exit_2(self):
        result = run_cli('missing-report.xml')
        self.assertEqual((result.returncode, result.stdout, result.stderr), (2, '', 'missing-report.xml: cannot read\n'))
    def test_no_args_exit_2(self):
        result = run_cli()
        self.assertEqual((result.returncode, result.stdout, result.stderr), (2, '', 'usage: cobertura-report-check FILE [FILE ...]\n'))
    def test_directory_path_exit_2(self):
        result = run_cli('samples')
        self.assertEqual((result.returncode, result.stdout, result.stderr), (2, '', 'samples: cannot read\n'))
    def test_minimal_one_miss_is_executable_not_covered(self): self.assertEqual(parse_report(report(cls(line(hits='0')))), ({('a.py', 1): False}, 0))
    def test_hits_positive_is_covered(self): self.assertEqual(parse_report(report(cls(line(hits='2')))), ({('a.py', 1): True}, 0))
    def test_missing_number_skipped(self): self.assert_skipped(None, '1')
    def test_missing_hits_skipped(self): self.assert_skipped('1', None)
    def test_number_zero_skipped(self): self.assert_skipped('0', '1')
    def test_number_leading_zero_skipped(self): self.assert_skipped('01', '1')
    def test_number_plus_sign_skipped(self): self.assert_skipped('+1', '1')
    def test_number_decimal_skipped(self): self.assert_skipped('1.0', '1')
    def test_hits_negative_skipped(self): self.assert_skipped('1', '-1')
    def test_hits_leading_zero_skipped(self): self.assert_skipped('1', '01')
    def test_hits_blank_skipped(self): self.assert_skipped('1', '')
    def test_hits_exponent_skipped(self): self.assert_skipped('1', '1e2')
    def test_whitespace_number_skipped(self): self.assert_skipped(' 1', '1')
    def test_duplicate_in_one_file_counts_once_and_any_hit_covers(self):
        self.assertEqual(parse_report(report(cls('<method>' + line(hits='0') + '</method>' + line()))), ({('a.py', 1): True}, 0))
    def test_two_files_same_identity_count_once(self):
        result = run_cli('samples/clean.xml', 'samples/clean.xml')
        self.assertEqual(result.stdout, 'files: 2\nexecutable: 1\ncovered: 1\npercent: 100.00\nskipped-lines: 0\n')
        self.assertEqual(result.returncode, 0)
    def test_two_classes_same_filename_in_one_file(self):
        self.assertEqual(parse_report(report(cls(line(hits='0')) + cls(line()))), ({('a.py', 1): True}, 0))
    def test_published_three_report_360_of_500_is_72(self):
        combined = {}
        for name in ('js-unit.xml', 'go-unit.xml', 'go-integration.xml'):
            lines, skipped = parse_report(Path('samples', name).read_bytes())
            self.assertEqual(skipped, 0)
            for key, value in lines.items(): combined[key] = combined.get(key, False) or value
        self.assertEqual((len(combined), sum(combined.values()), percent(sum(combined.values()), len(combined))), (500, 360, '72.00'))
    def test_branch_attributes_do_not_change_percent(self):
        a = report(cls('<line number="1" hits="1" branch="true" condition-coverage="0%"/>'), 'branch-rate="0" branches-covered="0" branches-valid="10"')
        b = report(cls('<line number="1" hits="1" branch="false" condition-coverage="100%"/>'), 'branch-rate="1" branches-covered="10" branches-valid="20"')
        self.assertEqual(parse_report(a), parse_report(b))
    def test_method_without_complexity_still_counts(self): self.assertEqual(len(parse_report(report(cls('<method>' + line() + '</method>')))[0]), 1)
    def test_lines_valid_disagreement_does_not_replace_count(self): self.assertEqual(len(parse_report(report(cls(line()), 'lines-valid="999" lines-covered="0"'))[0]), 1)
    def test_unknown_element_does_not_fail(self): self.assertEqual(len(parse_report(report('<other>' + cls(line()) + '</other>'))[0]), 1)
    def test_line_outside_class_ignored(self): self.assertEqual(parse_report(report(line())), ({}, 0))
    def test_class_missing_filename_skips_its_lines(self): self.assertEqual(parse_report(report(cls(line(), None))), ({}, 1))
    def test_empty_filename_skips_its_lines(self): self.assertEqual(parse_report(report(cls(line(), ''))), ({}, 1))
    def test_all_lines_skipped_is_zero_and_percent_undefined(self):
        lines, skipped = parse_report(report(cls(line('0'))))
        self.assertEqual((len(lines), skipped, percent(0, len(lines))), (0, 1, 'undefined'))
    def test_source_element_is_not_prefixed(self): self.assertEqual(parse_report(report('<sources><source>prefix</source></sources>' + cls(line())))[0], {('a.py', 1): True})
    def test_filename_not_normalized(self): self.assertEqual(len(parse_report(report(cls(line(), 'src/app.js') + cls(line(), './src/app.js')))[0]), 2)
    def test_nearest_class_owns_the_line(self): self.assertEqual(parse_report(report(cls(cls(line(), 'inner'), 'outer')))[0], {('inner', 1): True})
    def test_half_up_percent(self): self.assertEqual([percent(1, 8), percent(2, 3), percent(2469, 20000)], ['12.50', '66.67', '12.35'])
    def test_huge_hits_still_covered(self): self.assertEqual(parse_report(report(cls(line(hits='99999999999999999999'))))[0], {('a.py', 1): True})
    def test_commented_line_is_not_counted(self): self.assertEqual(parse_report(report(cls('<!-- ' + line() + ' -->'))), ({}, 0))
    def test_one_bad_file_suppresses_stdout(self):
        result = run_cli('samples/clean.xml', 'samples/not-cobertura.xml')
        self.assertEqual((result.returncode, result.stdout, result.stderr), (1, '', 'samples/not-cobertura.xml: not a Cobertura XML report\n'))
    def test_bad_wins_over_unreadable(self):
        result = run_cli('missing-report.xml', 'samples/not-cobertura.xml', 'samples')
        self.assertEqual((result.returncode, result.stdout, result.stderr), (1, '', 'missing-report.xml: cannot read\nsamples/not-cobertura.xml: not a Cobertura XML report\nsamples: cannot read\n'))
    def test_samples_clean_exit_0(self):
        result = run_cli('samples/clean.xml')
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, 'files: 1\nexecutable: 1\ncovered: 1\npercent: 100.00\nskipped-lines: 0\n', ''))
    def test_samples_not_cobertura_exit_1(self):
        result = run_cli('samples/not-cobertura.xml')
        self.assertEqual((result.returncode, result.stdout, result.stderr), (1, '', 'samples/not-cobertura.xml: not a Cobertura XML report\n'))
    def test_published_cli_output(self):
        result = run_cli('samples/js-unit.xml', 'samples/go-unit.xml', 'samples/go-integration.xml')
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, 'files: 3\nexecutable: 500\ncovered: 360\npercent: 72.00\nskipped-lines: 0\n', ''))
    def test_cli_on_samples_writes_no_files(self):
        before = {p: (p.stat().st_size, p.stat().st_mtime_ns) for p in Path('.').rglob('*') if p.is_file()}
        result = run_cli('samples/clean.xml', 'samples/js-unit.xml', 'samples/go-unit.xml', 'samples/go-integration.xml')
        after = {p: (p.stat().st_size, p.stat().st_mtime_ns) for p in Path('.').rglob('*') if p.is_file()}
        self.assertEqual(result.returncode, 0)
        self.assertEqual(before, after)
    def test_space_filename_is_not_trimmed(self): self.assertEqual(parse_report(report(cls(line(), ' a.py ')))[0], {(' a.py ', 1): True})
    def test_arbitrarily_long_number(self):
        number = '9' * 5000
        lines, skipped = parse_report(report(cls(line(number))))
        self.assertEqual((len(lines), skipped), (1, 0))

    def test_utf16_doctype_and_entity_rejected(self):
        doc = '<!DOCTYPE coverage [<!ENTITY x "a.py">]><coverage><class filename="&x;"><line number="1" hits="1"/></class></coverage>'
        for encoding in ('utf-16', 'utf-16-le', 'utf-16-be'):
            with self.subTest(encoding=encoding):
                self.assert_invalid(doc.encode(encoding))
        comment = '<!-- <!EnTiTy x> --><coverage/>'
        for encoding in ('utf-16', 'utf-16-le', 'utf-16-be'):
            with self.subTest(comment_encoding=encoding):
                self.assert_invalid(comment.encode(encoding))

    def test_utf16_valid_report_accepted(self):
        doc = '<coverage><class filename="a.py"><line number="1" hits="1"/></class></coverage>'
        for encoding in ('utf-16', 'utf-16-le', 'utf-16-be'):
            with self.subTest(encoding=encoding):
                self.assertEqual(parse_report(doc.encode(encoding)), ({('a.py', 1): True}, 0))

    def test_pyproject_restricts_package_discovery(self):
        pyproject = Path(__file__).resolve().parent.parent / 'pyproject.toml'
        text = pyproject.read_text(encoding='utf-8')
        self.assertIn('[tool.setuptools.packages.find]', text)
        self.assertIn('include = ["cobertura_report_check*"]', text)
        try:
            from setuptools.config.pyprojecttoml import apply_configuration
            from setuptools.dist import Distribution
        except ImportError:
            return
        dist = Distribution({'name': 'cobertura-report-check'})
        old_cwd = Path.cwd()
        try:
            import os
            os.chdir(pyproject.parent)
            apply_configuration(dist, pyproject)
            self.assertEqual(dist.packages, ['cobertura_report_check'])
        finally:
            os.chdir(old_cwd)
