"""Read the original Engine's Docker defaults before Server assembly.

This verifies a producer contract; it never rewrites Engine or operator settings.
The caller must verify the outer release archive SHA256 first.
"""
import argparse
import io
import json
from zipfile import ZipFile


def verify(archive, version, supported, newest, require_lb_upgrade_setting=False):
    parts = version.split('.') if isinstance(version, str) and len(version) <= 64 else []
    if len(parts) != 3 or any(not part or not part.isascii() or not part.isdecimal() for part in parts):
        raise ValueError('EngineVersionRequired')
    member = 'WEB-INF/lib/cattle-app-config-' + version + '.jar'
    with ZipFile(archive) as outer:
        if outer.namelist().count(member) != 1 or outer.getinfo(member).file_size > 16 * 1024 * 1024:
            raise ValueError('EngineAppConfigIdentityMismatch')
        nested = outer.read(member)
    path = 'META-INF/cattle/api-server/defaults.properties'
    with ZipFile(io.BytesIO(nested)) as inner:
        if inner.namelist().count(path) != 1 or inner.getinfo(path).file_size > 1024 * 1024:
            raise ValueError('EngineDockerDefaultsMissing')
        properties = inner.read(path).decode('utf-8')
        lines = properties.splitlines()
    expected = {'supported.docker.range': supported, 'newest.docker.version': newest}
    for key, value in expected.items():
        matches = [line.partition('=')[2] for line in lines if line.partition('=')[0] == key]
        if matches != [value]:
            raise ValueError('EngineDockerDefaultsMismatch:' + key)
    if require_lb_upgrade_setting:
        logical = properties.replace('\\\r\n', '').replace('\\\n', '')
        public = [line.partition('=')[2] for line in logical.splitlines()
                  if line.partition('=')[0].strip() == 'settings.public']
        if len(public) != 1 or [key.strip() for key in public[0].split(',')].count('lb.instance.image.upgrade') != 1:
            raise ValueError('EnginePublicLbUpgradeRecommendationMissing')
        expected['lbUpgradeRecommendationPublic'] = True
    return expected


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('archive', 'version', 'supported', 'newest'):
        p.add_argument('--' + name, required=True)
    p.add_argument('--require-lb-upgrade-setting', action='store_true')
    a = p.parse_args()
    print(json.dumps({'status': 'ENGINE_DOCKER_DEFAULTS_OK',
                      **verify(a.archive, a.version, a.supported, a.newest, a.require_lb_upgrade_setting)}))
