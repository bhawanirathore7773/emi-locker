"""Local debug-only build readiness and optional verified build. No device commands."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parent
ANDROID = ROOT / 'android'
GRADLE_VERSION = '8.9'
BUILD_TOOLS = '34.0.0'


def executable_in(directory, name):
    if directory is None:
        return None
    return next((str(directory / candidate) for candidate in (name, name + '.exe', name + '.bat') if (directory / candidate).is_file()), None)


def output(command, cwd=None, env=None):
    return subprocess.run(command, cwd=cwd, env=env, check=True, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, text=True, timeout=60).stdout


def preflight(env=None):
    env = dict(os.environ if env is None else env)
    java_home = Path(env['JAVA_HOME']) if env.get('JAVA_HOME') else None
    java = executable_in(java_home / 'bin', 'java') if java_home else shutil.which('java', path=env.get('PATH', ''))
    gradle = shutil.which('gradle', path=env.get('PATH', ''))
    sdk = Path(env.get('ANDROID_HOME') or env['ANDROID_SDK_ROOT']) if env.get('ANDROID_HOME') or env.get('ANDROID_SDK_ROOT') else None
    checks = {}
    def record(name, ok, detail):
        checks[name] = {'ok': bool(ok), 'detail': detail}
    java_version = ''
    if java:
        try:
            java_version = output([java, '-version'], env=env)
        except (OSError, subprocess.SubprocessError):
            pass
    match = re.search(r'version "(\d+)', java_version)
    javac = executable_in(Path(java).parent, 'javac') if java else None
    record('jdk17', match is not None and match.group(1) == '17' and javac is not None,
           'JDK 17 required by this reproducible lab profile; detected ' + (match.group(1) if match else 'none'))
    gradle_version = ''
    if gradle:
        try:
            gradle_version = output([gradle, '--version'], cwd=ANDROID, env=env)
        except (OSError, subprocess.SubprocessError):
            pass
    match = re.search(r'^Gradle (\S+)\s*$', gradle_version, re.M)
    record('gradle89', match is not None and match.group(1) == GRADLE_VERSION,
           'Gradle 8.9 required; detected ' + (match.group(1) if match else 'none'))
    same_sdk = not (env.get('ANDROID_HOME') and env.get('ANDROID_SDK_ROOT')) or Path(env['ANDROID_HOME']).resolve() == Path(env['ANDROID_SDK_ROOT']).resolve()
    # A stale local.properties may override the chosen SDK; reject rather than edit it.
    local_properties = ANDROID / 'local.properties'
    record('sdk_environment', sdk is not None and sdk.is_dir() and same_sdk and not local_properties.exists(),
           'Set ANDROID_HOME to the SDK directory; use the same path in ANDROID_SDK_ROOT if set. For this CLI profile, move local.properties aside first if present.')
    record('platform35', sdk is not None and (sdk / 'platforms/android-35/android.jar').is_file(), 'Install SDK platforms;android-35')
    tools = sdk / 'build-tools' / BUILD_TOOLS if sdk else None
    signer = executable_in(tools, 'apksigner')
    record('build_tools', signer is not None and executable_in(tools, 'aapt2') is not None, 'Install build-tools;' + BUILD_TOOLS)
    adb = executable_in(sdk / 'platform-tools' if sdk else None, 'adb')
    record('platform_tools', adb is not None, 'Install platform-tools for later device acceptance')
    return checks, gradle, signer, env


def verify_debug_apk(apk, signer, env):
    if not apk.is_file():
        raise RuntimeError('Gradle completed without expected debug APK')
    with zipfile.ZipFile(apk) as archive:
        if archive.testzip() is not None or not {'AndroidManifest.xml', 'classes.dex'} <= set(archive.namelist()):
            raise RuntimeError('Invalid APK archive')
    return output([signer, 'verify', '--verbose', str(apk)], env=env)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build', action='store_true', help='Run debug lint and assembly only after successful preflight')
    args = parser.parse_args()
    checks, gradle, signer, env = preflight()
    ready = all(item['ok'] for item in checks.values())
    print(json.dumps({'preflight_ready': ready, 'checks': checks, 'apk_verified': False}, indent=2), flush=True)
    if not ready:
        return 2
    if not args.build:
        return 0
    apk = ANDROID / 'app/build/outputs/apk/debug/app-debug.apk'
    try:
        subprocess.run([gradle, '--no-daemon', ':app:clean', ':app:lintDebug', ':app:assembleDebug'],
                       cwd=ANDROID, env=env, check=True)
        print(verify_debug_apk(apk, signer, env))
    except (OSError, subprocess.SubprocessError, RuntimeError, zipfile.BadZipFile) as error:
        print(f'Debug build/verification failed: {error}', file=sys.stderr)
        return 1
    print(json.dumps({'apk_verified': True, 'apk': str(apk), 'physical_testing': False, 'mode': 'SIMULATION_ONLY'}))
    return 0


if __name__ == '__main__':
    sys.exit(main())
