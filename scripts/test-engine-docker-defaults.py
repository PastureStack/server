"""Reject stale or broadened Docker defaults against native Engine archive bytes."""
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import warnings
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('engine_defaults', ROOT / 'server/artifacts/verify-engine-docker-defaults.py')
owner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(owner)
VERSION = '0.183.402'
RANGE = '~v1.12.3 || ~v1.13.0 || ~v17.03.0 || ~v17.06.0 || ~v17.09.0 || ~v17.12.0 || ~v18.03.0 || ~v18.06.0 || ~v18.09.0 || ~v19.03.2 || v24.0.9 || >=v29.4.1 <=v29.7.2 || v29.8.0 || v29.10.1'


def archive(properties=None, version=VERSION, duplicate=False):
    inner, outer = io.BytesIO(), io.BytesIO()
    if properties is None:
        properties = 'supported.docker.range=' + RANGE + '\nnewest.docker.version=v29.10.1\n'
    with ZipFile(inner, 'w') as z:
        z.writestr('META-INF/cattle/api-server/defaults.properties', properties)
    with ZipFile(outer, 'w') as z, warnings.catch_warnings():
        warnings.simplefilter('ignore', UserWarning)
        name = 'WEB-INF/lib/cattle-app-config-' + version + '.jar'
        z.writestr(name, inner.getvalue())
        if duplicate:
            z.writestr(name, inner.getvalue())
    outer.seek(0)
    return outer


class EngineDefaults(unittest.TestCase):
    def test_current_original_properties(self):
        self.assertEqual(owner.verify(archive(), VERSION, RANGE, 'v29.10.1')['supported.docker.range'], RANGE)

    def test_old_range_and_newest_are_rejected(self):
        for supported, newest in [(RANGE.rsplit(' || ', 1)[0], 'v29.10.1'), (RANGE, 'v29.8.0'), ('>=v1.0.0', 'v29.10.1')]:
            with self.subTest(supported=supported, newest=newest), self.assertRaisesRegex(ValueError, 'EngineDockerDefaultsMismatch'):
                owner.verify(archive(), VERSION, supported, newest)

    def test_missing_or_duplicate_property_is_rejected(self):
        for value in ['', 'newest.docker.version=v29.10.1\n', 'supported.docker.range=' + RANGE + '\nnewest.docker.version=v29.10.1\nnewest.docker.version=v29.10.1\n']:
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, 'EngineDockerDefaultsMismatch'):
                owner.verify(archive(value), VERSION, RANGE, 'v29.10.1')

    def test_wrong_or_duplicate_producer_jar_is_rejected(self):
        for source in [archive(version='0.183.395'), archive(duplicate=True)]:
            with self.assertRaisesRegex(ValueError, 'EngineAppConfigIdentityMismatch'):
                owner.verify(source, VERSION, RANGE, 'v29.10.1')

    def test_invalid_and_unbounded_version_is_rejected(self):
        for version in ['0.183', '0.183.x', '0.' + '0' * 10000 + '.1', '０.183.396']:
            with self.subTest(version=version[:30]), self.assertRaisesRegex(ValueError, 'EngineVersionRequired'):
                owner.verify(archive(), version, RANGE, 'v29.10.1')

    def test_consumer_validates_actual_archive_before_assembly(self):
        docker = (ROOT / 'server/Dockerfile.web-compose-release').read_text()
        call = 'python3 /usr/local/bin/verify-engine-docker-defaults'
        self.assertIn('COPY artifacts/verify-engine-docker-defaults.py /usr/local/bin/verify-engine-docker-defaults', docker)
        self.assertLess(docker.index('echo "${ORCHESTRATION_ENGINE_ARTIFACT_SHA256}  ${engine_archive}" | sha256sum -c -;'), docker.index(call))
        self.assertLess(docker.index(call), docker.index('FROM ${BASE_IMAGE}'))
        self.assertIn('--supported "${SUPPORTED_DOCKER_RANGE}" --newest "${NEWEST_DOCKER_VERSION}"', docker)
        self.assertIn('--newest "${NEWEST_DOCKER_VERSION}" --require-lb-upgrade-setting;', docker)
        for line in ('ARG SUPPORTED_DOCKER_RANGE="' + RANGE + '"', 'ARG NEWEST_DOCKER_VERSION=v29.10.1'):
            self.assertEqual(docker.splitlines().count(line), 1)

    def test_public_recommendation_requires_exact_single_property_membership(self):
        base = 'supported.docker.range=' + RANGE + '\nnewest.docker.version=v29.10.1\n'
        valid = base + 'settings.public=lb.instance.image, \\\n  lb.instance.image.upgrade, \\\n  account.version\n'
        self.assertTrue(owner.verify(archive(valid), VERSION, RANGE, 'v29.10.1', True)['lbUpgradeRecommendationPublic'])
        for text in (base, valid.replace('lb.instance.image.upgrade,', 'lb.instance.image.upgrade.fake,'),
                     valid + 'settings.public=lb.instance.image.upgrade\n',
                     valid.replace('account.version', 'lb.instance.image.upgrade')):
            with self.assertRaisesRegex(ValueError, 'EnginePublicLbUpgradeRecommendationMissing'):
                owner.verify(archive(text), VERSION, RANGE, 'v29.10.1', True)

    def test_actual_cli_cannot_ignore_the_required_recommendation_flag(self):
        base = 'supported.docker.range=' + RANGE + '\nnewest.docker.version=v29.10.1\n'
        with tempfile.TemporaryDirectory() as folder:
            jar = Path(folder) / 'fixture.jar'
            for has_setting in (False, True):
                jar.write_bytes(archive(base + ('settings.public=lb.instance.image.upgrade\n' if has_setting else '')).getvalue())
                command = [sys.executable, str(ROOT / 'server/artifacts/verify-engine-docker-defaults.py'),
                           '--archive', str(jar), '--version', VERSION, '--supported', RANGE,
                           '--newest', 'v29.10.1', '--require-lb-upgrade-setting']
                result = subprocess.run(command, capture_output=True, text=True, timeout=15)
                self.assertEqual(result.returncode == 0, has_setting)
                if has_setting:
                    self.assertTrue(json.loads(result.stdout)['lbUpgradeRecommendationPublic'])


if __name__ == '__main__':
    unittest.main()
