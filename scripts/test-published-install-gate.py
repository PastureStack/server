"""Offline, in-memory checks of the changed published-install contract only."""
import pathlib
import re
import subprocess
import tempfile
import shutil
import os
import unittest
from unittest.mock import patch

REPO = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = (REPO / 'scripts/check-server-api-explorer-patch.sh').read_text(encoding='utf-8')
MARKER = '# Install examples must follow the highest actually published numeric release;'
ADAPTER = SCRIPT.split(MARKER, 1)[1].split("python3 - <<'PY'\n", 1)[1].split('\nPY\n', 1)[0]
INSTALL_IMAGE = 'ghcr.io/pasturestack/server:v1.6.498'
PUBLISHED_IMAGE = INSTALL_IMAGE + '@sha256:bd8671e99fbf3661f91d6667f6cb04b16ade89a8d463ae872ffd84ce1e65a6e7'
PERFORMANCE = 'docs/performance/README.md'
DOCS_INDEX = 'docs/README.md'
FILES = {
    'README.md': ('## Current release\n\n'
                  '[Server v1.6.498](https://github.com/PastureStack/server/releases/tag/v1.6.498)\n'
                  'Engine `v0.183.326`, Web Console `1.6.149` / optional Bridge `0.2.17`.\n'
                  '[release note](docs/releases/server-1.6.498.md)\n\n## Quick start\n\n'
                  '```sh\ndocker run\n  ' + INSTALL_IMAGE + '\n```\n\n```yaml\nservices:\n  server:\n    image: ' + INSTALL_IMAGE + '\n```\n'),
    PERFORMANCE: '```yaml\nservices:\n  server:\n    image: ' + INSTALL_IMAGE + '\n```\n',
    DOCS_INDEX: ('- [Current Server v1.6.498](releases/server-1.6.498.md) — '
                 'Engine `0.183.326` / Web Console `1.6.149` / optional Bridge `0.2.17`.\n'),
    'COMPATIBILITY.md': 'Server v1.6.499 preparing; no published digest.\nPublished Server v1.6.498\n' + PUBLISHED_IMAGE,
    'docs/releases/server-1.6.498.md': '# Server v1.6.498\n\nOfficially published: ' + PUBLISHED_IMAGE,
}
CANDIDATE_IMAGE = 'ghcr.io/pasturestack/server:v1.6.537'
CANDIDATE_FILES = dict(FILES)
intro, quick = FILES['README.md'].split('## Quick start', 1)
CANDIDATE_FILES['README.md'] = (
    '<a id="current-release"></a>\n\n' +
    intro.replace('## Current release', '## Current source candidate') +
    'Server `v1.6.537` is a prepared source candidate, not a published image.\n'
    '[candidate note](docs/releases/server-1.6.537.md)\n\n## Quick start\n\n'
    'run them only after its official release\nThis candidate is not yet available\n' +
    quick.replace(INSTALL_IMAGE, CANDIDATE_IMAGE))
CANDIDATE_FILES[PERFORMANCE] = (
    'run it only after its official release and image have been published and read back.\n'
    'is not yet available from GHCR\n[candidate note](../releases/server-1.6.537.md)\n' +
    FILES[PERFORMANCE].replace(INSTALL_IMAGE, CANDIDATE_IMAGE))
CANDIDATE_FILES['COMPATIBILITY.md'] = (
    '## Server v1.6.537 prepared, not published\n\n' + FILES['COMPATIBILITY.md'])
CANDIDATE_FILES['docs/releases/server-1.6.537.md'] = (
    '# Server v1.6.537 candidate\n\n'
    'Prepared source only; no Server image or release has been published.\n')



def verify_docs_entry(files):
    context = re.search(r'(?ms)^## Current (?:release|source candidate)\n(.*?)(?=^## |\Z)', files['README.md'])
    tags = re.findall(r'https://github\.com/PastureStack/server/releases/tag/(v[0-9]+\.[0-9]+\.[0-9]+)(?=[)\s])', context[1] if context else '')
    entries = re.findall(r'(?ms)^- \[Current Server (v[0-9]+\.[0-9]+\.[0-9]+)\]\(([^)]+)\)(.*?)(?=^- |\Z)', files.get(DOCS_INDEX, ''))
    if len(tags) != 1 or len(entries) != 1 or entries[0][:2] != (tags[0], 'releases/server-' + tags[0][1:] + '.md'):
        raise SystemExit('SERVER_CURRENT_DOCS_INDEX_MISMATCH')
    for pattern in (r'\bEngine\s+`?v?([0-9]+\.[0-9]+\.[0-9]+)`?',
                    r'\bWeb Console\s+`?([0-9]+\.[0-9]+\.[0-9]+)`?',
                    r'\b[Bb]ridge\s+`?([0-9]+\.[0-9]+\.[0-9]+)`?'):
        current = re.findall(pattern, context[1])
        indexed = re.findall(pattern, entries[0][2])
        if len(current) != 1 or indexed != current:
            raise SystemExit('SERVER_CURRENT_DOCS_COMPONENTS_MISMATCH')


def verify(files):
    def read(file, **_):
        return files[file.as_posix()]
    with patch.object(pathlib.Path, 'read_text', read), patch('builtins.print'):
        exec(compile(ADAPTER, 'published-install-contract', 'exec'), {})
    verify_docs_entry(files)


class Tests(unittest.TestCase):
    def test_actual_shell_header_dispatch_accepts_lf_and_crlf(self):
        # Execute the actual dispatch, not a second Python implementation.
        block=SCRIPT.split('# The earlier install proof validates the actual candidate/published body and identities.\n',1)[1].split('\nfor historical_v481_marker',1)[0]
        shell=shutil.which('sh' if os.name=='nt' else 'bash')
        self.assertIsNotNone(shell,'A native shell is required for the actual dispatch test')
        with tempfile.TemporaryDirectory() as directory:
            readme=pathlib.Path(directory)/'README.md'
            probe=pathlib.Path(directory)/'header-probe.sh'
            probe.write_text('set -euo pipefail\nrequire_marker() { grep -F -- "$2" "$1" >/dev/null; }\n'+block,encoding='utf-8',newline='\n')
            for ending in ('\n','\r\n'):
                readme.write_bytes(('## Current release'+ending).encode())
                result=subprocess.run([shell,probe.resolve().as_posix()],cwd=directory,capture_output=True)
                self.assertEqual(result.returncode,0,result.stderr.decode())
            for heading in ('## Current release extra','Current release','## Prepared update'):
                readme.write_text(heading+'\n')
                result=subprocess.run([shell,probe.resolve().as_posix()],cwd=directory,capture_output=True)
                self.assertNotEqual(result.returncode,0)
                self.assertIn(b'SERVER_CURRENT_README_STATUS_MISSING',result.stderr)
    def test_checked_out_install_documents_match_actual_latest_publication(self):
        readme = (REPO / 'README.md').read_text(encoding='utf-8')
        tags = set(re.findall(r'https://github\.com/PastureStack/server/releases/tag/(v[0-9]+\.[0-9]+\.[0-9]+)', readme))
        files = {'README.md': readme, 'COMPATIBILITY.md': (REPO / 'COMPATIBILITY.md').read_text(encoding='utf-8'),
                 PERFORMANCE: (REPO / PERFORMANCE).read_text(encoding='utf-8'),
                 DOCS_INDEX: (REPO / DOCS_INDEX).read_text(encoding='utf-8')}
        note_paths = {'docs/releases/server-' + tag[1:] + '.md' for tag in tags}
        note_paths.update(re.findall(r'\((docs/releases/server-[0-9.]+\.md)\)', readme))
        for name in note_paths:
            notes = REPO / name
            if notes.is_file():
                files[name] = notes.read_text(encoding='utf-8')
        verify(files)
        docs = files[DOCS_INDEX]
        mutations = [
            (re.sub(r'(?<=Current Server )v[0-9]+\.[0-9]+\.[0-9]+', 'v1.6.583', docs, count=1), 'DOCS_INDEX_MISMATCH'),
            (re.sub(r'(?<=releases/server-)[0-9]+\.[0-9]+\.[0-9]+', '1.6.583', docs, count=1), 'DOCS_INDEX_MISMATCH'),
            ('', 'DOCS_INDEX_MISMATCH'),
        ]
        for pattern in (r'(Engine\s+`?v?)[0-9]+\.[0-9]+\.[0-9]+',
                        r'(Web Console\s+`?)[0-9]+\.[0-9]+\.[0-9]+',
                        r'([Bb]ridge\s+`?)[0-9]+\.[0-9]+\.[0-9]+'):
            mutations.append((re.sub(pattern, lambda match: match[1] + '0.0.0', docs, count=1), 'DOCS_COMPONENTS_MISMATCH'))
        for changed, code in mutations:
            with self.subTest(docs=changed):
                stale = dict(files); stale[DOCS_INDEX] = changed
                with self.assertRaisesRegex(SystemExit, code):
                    verify(stale)

    def test_explicit_537_candidate_keeps_publication_evidence_and_numeric_examples(self):
        verify(CANDIDATE_FILES)
        files = dict(CANDIDATE_FILES)
        files['COMPATIBILITY.md'] = files['COMPATIBILITY.md'].replace(PUBLISHED_IMAGE, '')
        with self.assertRaisesRegex(SystemExit, 'IDENTITY_MISSING'):
            verify(files)

    def test_numeric_candidate_advances_without_relabeling_the_gate(self):
        for version in ('1.6.538', '1.6.539'):
            files = {name.replace('1.6.537', version): value.replace('1.6.537', version)
                     for name, value in CANDIDATE_FILES.items()}
            verify(files)

    def test_candidate_cannot_hide_warning_mismatch_or_fabricate_publication(self):
        for name, old, new, error in (
                ('README.md', '<a id="current-release"></a>', '', 'DISCLOSURE_MISSING'),
                ('README.md', 'run them only after its official release', '', 'DISCLOSURE_MISSING'),
                (PERFORMANCE, 'is not yet available from GHCR', '', 'DISCLOSURE_MISSING'),
                (PERFORMANCE, CANDIDATE_IMAGE, INSTALL_IMAGE, 'PERFORMANCE_MISMATCH'),
                ('docs/releases/server-1.6.537.md', '# Server v1.6.537 candidate', '# Server v1.6.537', 'NOTES_MISMATCH'),
                ('README.md', 'Server `v1.6.537` is a prepared source candidate, not a published image.',
                 'Server `v1.6.537` is a prepared source candidate, not a published image.\n' +
                 CANDIDATE_IMAGE + '@sha256:' + 'a' * 64, 'PUBLICATION_MISMATCH'),
                ('COMPATIBILITY.md', '## Server v1.6.537 prepared, not published',
                 '## Server v1.6.537 published\n' + CANDIDATE_IMAGE + '@sha256:' + 'a' * 64,
                 'PUBLICATION_MISMATCH')):
            with self.subTest(name=name, old=old):
                files = dict(CANDIDATE_FILES)
                files[name] = files[name].replace(old, new)
                with self.assertRaisesRegex(SystemExit, error):
                    verify(files)

    def test_actual_537_publication_needs_correct_docs_not_a_gate_code_change(self):
        files = dict(FILES)
        files['README.md'] = files['README.md'].replace('v1.6.498', 'v1.6.537').replace('server-1.6.498.md', 'server-1.6.537.md')
        files[PERFORMANCE] = files[PERFORMANCE].replace('v1.6.498', 'v1.6.537')
        files[DOCS_INDEX] = files[DOCS_INDEX].replace('v1.6.498', 'v1.6.537').replace('server-1.6.498.md', 'server-1.6.537.md')
        image = CANDIDATE_IMAGE + '@sha256:' + 'a' * 64
        files['COMPATIBILITY.md'] += '\n' + image
        files['docs/releases/server-1.6.537.md'] = '# Server v1.6.537\n\nOfficially published: ' + image
        verify(files)
        files['docs/releases/server-1.6.537.md'] = CANDIDATE_FILES['docs/releases/server-1.6.537.md']
        with self.assertRaisesRegex(SystemExit, 'QUICK_START_MISMATCH'):
            verify(files)

    def test_current_release_and_quick_start_need_no_readme_history(self):
        self.assertNotRegex(FILES['README.md'], r'(?m)^## v[0-9]')
        verify(FILES)

    def test_preparing_higher_release_without_digest_is_not_installable(self):
        files = dict(FILES)
        files['COMPATIBILITY.md'] = '## Server v1.6.999 preparing\n\nNo publication yet.\n\n' + files['COMPATIBILITY.md']
        verify(files)

    def test_missing_or_ambiguous_current_release_link_rejected(self):
        for readme in (FILES['README.md'].replace('## Current release', '## Release'),
                       FILES['README.md'].replace('[release note]', '[other](https://github.com/PastureStack/server/releases/tag/v1.6.497)\n[release note]')):
            with self.subTest(readme=readme):
                files = dict(FILES)
                files['README.md'] = readme
                with self.assertRaisesRegex(SystemExit, 'IDENTITY_MISSING'):
                    verify(files)

    def test_previous_install_target_rejected(self):
        files = dict(FILES)
        first, quick = files['README.md'].split('## Quick start', 1)
        files['README.md'] = first + '## Quick start' + quick.replace(INSTALL_IMAGE, INSTALL_IMAGE.replace('v1.6.498', 'v1.6.497'))
        with self.assertRaisesRegex(SystemExit, 'QUICK_START_MISMATCH'):
            verify(files)

    def test_entire_previous_install_target_rejected_by_publication_evidence(self):
        files = dict(FILES)
        old_image = PUBLISHED_IMAGE.replace('v1.6.498', 'v1.6.497')
        files['README.md'] = files['README.md'].replace('v1.6.498', 'v1.6.497').replace('server-1.6.498.md', 'server-1.6.497.md')
        files[PERFORMANCE] = files[PERFORMANCE].replace('v1.6.498', 'v1.6.497')
        files['COMPATIBILITY.md'] += '\n' + old_image
        files['docs/releases/server-1.6.497.md'] = '# Server v1.6.497\n' + old_image
        with self.assertRaisesRegex(SystemExit, 'QUICK_START_MISMATCH'):
            verify(files)

    def test_release_notes_link_and_heading_must_match_current_release(self):
        for name, old, new in (
                ('README.md', 'docs/releases/server-1.6.498.md', 'docs/releases/server-1.6.497.md'),
                ('docs/releases/server-1.6.498.md', '# Server v1.6.498', '# Server v1.6.497')):
            with self.subTest(name=name):
                files = dict(FILES)
                files[name] = files[name].replace(old, new)
                with self.assertRaisesRegex(SystemExit, 'QUICK_START_MISMATCH'):
                    verify(files)

    def test_docker_compose_identity_mismatch_rejected(self):
        files = dict(FILES)
        files['README.md'] = files['README.md'].replace('    image: ' + INSTALL_IMAGE, '    image: ' + INSTALL_IMAGE[:-1] + '0')
        with self.assertRaisesRegex(SystemExit, 'QUICK_START_MISMATCH'):
            verify(files)

    def test_each_install_example_rejects_invalid_or_missing_reference(self):
        invalid = (
            INSTALL_IMAGE.replace('v1.6.498', 'v1.6.497'),
            PUBLISHED_IMAGE,
            'ghcr.io/pasturestack/server:' + 'a' * 40,
            'ghcr.io/pasturestack/server:sha-' + 'a' * 40,
            INSTALL_IMAGE + '-unexpected',
            INSTALL_IMAGE + ')unexpected',
            INSTALL_IMAGE + ';unexpected',
            'ghcr.io/pasturestack/server:latest',
            'ghcr.io/pasturestack/server:${SERVER_VERSION}',
            'ghcr.io/pasturestack/server:<version>',
            'ghcr.io/pasturestack/server:v1.6.x',
            '',
        )
        for name, prefix, error in (
                ('README.md', '  ', 'QUICK_START_MISMATCH'),
                ('README.md', '    image: ', 'QUICK_START_MISMATCH'),
                (PERFORMANCE, '    image: ', 'PERFORMANCE_MISMATCH')):
            for replacement in invalid:
                with self.subTest(name=name, prefix=prefix, replacement=replacement):
                    files = dict(FILES)
                    files[name] = files[name].replace(prefix + INSTALL_IMAGE, prefix + replacement)
                    with self.assertRaisesRegex(SystemExit, error):
                        verify(files)

    def test_duplicate_performance_install_reference_rejected(self):
        files = dict(FILES)
        files[PERFORMANCE] += '\n' + FILES[PERFORMANCE]
        with self.assertRaisesRegex(SystemExit, 'PERFORMANCE_MISMATCH'):
            verify(files)

    def test_versioned_publication_identity_must_match_without_suffix(self):
        for name in ('COMPATIBILITY.md', 'docs/releases/server-1.6.498.md'):
            for replacement in (PUBLISHED_IMAGE[:-1] + '0', PUBLISHED_IMAGE + '-unexpected', ''):
                with self.subTest(name=name, replacement=replacement):
                    files = dict(FILES)
                    files[name] = files[name].replace(PUBLISHED_IMAGE, replacement)
                    with self.assertRaisesRegex(SystemExit, 'MISMATCH|IDENTITY_MISSING'):
                        verify(files)

    def test_next_published_numeric_release_without_gate_relabel(self):
        files = dict(FILES)
        next_image = 'ghcr.io/pasturestack/server:v1.6.500@sha256:' + 'a' * 64
        files['README.md'] = files['README.md'].replace('v1.6.498', 'v1.6.500').replace('server-1.6.498.md', 'server-1.6.500.md')
        files[PERFORMANCE] = files[PERFORMANCE].replace('v1.6.498', 'v1.6.500')
        files[DOCS_INDEX] = files[DOCS_INDEX].replace('v1.6.498', 'v1.6.500').replace('server-1.6.498.md', 'server-1.6.500.md')
        files['COMPATIBILITY.md'] += '\n' + next_image
        files['docs/releases/server-1.6.500.md'] = '# Server v1.6.500\n\n' + next_image
        verify(files)


if __name__ == '__main__':
    unittest.main(verbosity=2)
