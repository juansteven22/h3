"""Build the isolated test APK on Linux/CI. No phone installation or original app replacement."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
PIN = 'a693b2156f1e5f4b3dac15b477570649faf0a69f'
URL = 'https://github.com/OpenCommunityEdition/OpenCE.git'
APP_ID = 'com.halo.decomp.floodice'


def run(command, cwd=None):
    print('+ ' + ' '.join(map(str, command)), flush=True)
    subprocess.run(list(map(str, command)), cwd=cwd, check=True)


def draw_icon(app, lab):
    icon = app / 'src/main/res/drawable/edition.xml'
    icon.parent.mkdir(parents=True, exist_ok=True)
    bg = "#291547" if lab else "#092849"
    ring = "#C693FF" if lab else "#60CFFF"
    glyph = ("""
    <path android:fillColor="#F5F0FF" android:pathData="M42,22 H66 V29 H62 V43 L82,75 Q86,84 75,85 H33 Q22,84 26,75 L46,43 V29 H42 Z"/>
    <path android:fillColor="#432565" android:pathData="M52,29 H56 V46 L65,60 Q57,57 51,61 L43,61 L52,46 Z"/>
    <path android:fillColor="#45E5C5" android:pathData="M41,63 Q46,66 55,63 Q62,60 68,64 L76,78 H32 Z"/>
    <path android:fillColor="#FFFFFF" android:pathData="M47,68 a3,3 0,1 0,0.1 0 M60,72 a2,2 0,1 0,0.1 0"/>""" if lab else """
    <path android:fillColor="#F7FCFF" android:pathData="M54,23 L84,43 L84,56 L54,37 L24,56 L24,43 Z M54,43 L84,62 L84,74 L54,57 L24,74 L24,62 Z"/>
    <path android:fillColor="#FFC84A" android:pathData="M54,63 L59,72 L70,73 L62,80 L64,89 L54,84 L44,89 L46,80 L38,73 L49,72 Z"/>""")
    icon.write_text(f"""<vector xmlns:android="http://schemas.android.com/apk/res/android" android:width="108dp" android:height="108dp" android:viewportWidth="108" android:viewportHeight="108">
    <path android:fillColor="{bg}" android:pathData="M22,0 H86 Q108,0 108,22 V86 Q108,108 86,108 H22 Q0,108 0,86 V22 Q0,0 22,0 Z"/>
    <path android:strokeColor="{ring}" android:strokeWidth="3" android:fillColor="@android:color/transparent" android:pathData="M54,7 A47,47 0,1 1,53.99 7 Z"/>
    {glyph}
</vector>""", encoding="utf-8")


def isolate_app(source):
    app = source / 'port/android/app'
    gradle = app / 'build.gradle'
    text = gradle.read_text(encoding='utf-8')
    pattern = r'(\bapplicationId\s*(?:=\s*)?)[\"\']com\.halo\.decomp[\"\']'
    text, count = re.subn(pattern, lambda m: m[1] + '"' + APP_ID + '"', text)
    if count != 1:
        raise RuntimeError('Unexpected upstream applicationId; stopped before packaging.')
    changes = {gradle: text}
    specifications = (
        (app / 'src/main/AndroidManifest.xml',
         [('android:authorities="com.halo.decomp.update"', 'android:authorities="' + APP_ID + '.update"'),
          ('android:label="@string/app_name"', 'android:label="Halo Campaña"')]),
        (app / 'src/main/res/xml/mcc_shortcuts.xml',
         [('android:targetPackage="com.halo.decomp"', 'android:targetPackage="' + APP_ID + '"')]),
        (app / 'src/main/java/com/halo/decomp/UpdateProvider.java',
         [('static final String AUTHORITY = "com.halo.decomp.update";',
           'static final String AUTHORITY = BuildConfig.APPLICATION_ID + ".update";')]),
    )
    for file, replacements in specifications:
        text = file.read_text(encoding='utf-8')
        for before, after in replacements:
            if text.count(before) != 1:
                raise RuntimeError(f'Unexpected Android component in {file}; no packaging performed.')
            text = text.replace(before, after, 1)
        changes[file] = text
    manifest = app / 'src/main/AndroidManifest.xml'
    if changes[manifest].count('@mipmap/ic_launcher') != 1:
        raise RuntimeError('Unexpected launcher icon')
    changes[manifest] = changes[manifest].replace('@mipmap/ic_launcher', '@drawable/edition')
    draw_icon(app, False)
    for file, text in changes.items():
        file.write_text(text, encoding='utf-8')


def main(args):
    out = ROOT / 'android_test'
    out.mkdir(exist_ok=True)
    preflight = {'host': platform.system(), 'requires_linux': True, 'apk_built': False,
                 'tools': {n: shutil.which(n) for n in ('git', 'bash', 'ninja', 'clang', 'cmake', 'java')},
                 'android_home': os.environ.get('ANDROID_HOME'), 'ndk_home': os.environ.get('ANDROID_NDK_HOME')}
    (out / 'preflight.json').write_text(json.dumps(preflight, indent=2) + '\n', encoding='utf-8')
    if args.check:
        print(json.dumps(preflight, indent=2))
        return 0 if platform.system() == 'Linux' else 2
    if platform.system() != 'Linux':
        raise RuntimeError('Upstream Android compilation requires Linux/WSL. No APK was generated.')
    source = out / 'opence'
    if source.exists():
        raise RuntimeError(f'Preserving existing build directory {source}; use a fresh workspace.')
    if not args.fetch:
        raise RuntimeError('Use --fetch to obtain the exact public upstream revision in a new directory.')
    run(['git', 'init', source])
    run(['git', 'remote', 'add', 'origin', URL], source)
    run(['git', 'fetch', '--depth=1', 'origin', PIN], source)
    run(['git', 'checkout', '--detach', PIN], source)
    patch = ROOT / 'integration/opence_pureforms.patch'
    run(['git', 'apply', '--check', patch], source)
    run(['git', 'apply', patch], source)
    isolate_app(source)
    if args.setup:
        setup = source / 'tools/wsl_setup_android.sh'
        if not setup.is_file():
            raise RuntimeError('The upstream Linux dependency setup is missing.')
        run(['bash', 'tools/wsl_setup_android.sh'], source)
    # Use upstream's complete CI path, including native staging, Gradle and notices.
    run([sys.executable, 'tools/ci_build.py', 'android', 'debug'], source)
    apk = source / 'port/android/app/build/outputs/apk/debug/app-debug.apk'
    if not apk.is_file():
        raise RuntimeError('No APK was produced at the upstream output path.')
    with zipfile.ZipFile(apk) as archive:
        names = archive.namelist()
        if 'AndroidManifest.xml' not in names or 'classes.dex' not in names or \
            not any(n.endswith('/arm64-v8a/libopence.so') for n in names):
            raise RuntimeError('APK is missing an expected Android component.')
    destination = out / 'OpenCE_Flood_Pureforms_Test.apk'
    shutil.copyfile(apk, destination)
    distribution = out / 'distribution'
    shutil.copytree(source / 'dist/halo-android-debug', distribution)
    shutil.copyfile(ROOT / 'THIRD_PARTY_NOTICES.txt', distribution / 'Flood-THIRD_PARTY_NOTICES.txt')
    # Reuse the compiled native code but isolate the test maps, saves, provider and launcher.
    lab_id = 'com.halo.decomp.pureformscover'
    module = source / 'port/android/app'
    for name in ['build.gradle', 'src/main/AndroidManifest.xml', 'src/main/res/xml/mcc_shortcuts.xml']:
        path = module / name
        old = path.read_text(encoding='utf-8')
        if APP_ID not in old:
            raise RuntimeError('Application ID missing in ' + name)
        path.write_text(old.replace(APP_ID,lab_id).replace('Halo Campaña','Halo Lab'), encoding='utf-8')
    draw_icon(module, True)
    run(['./gradlew','--console=plain','-q','assembleDebug'], source/'port/android')
    lab = distribution / 'Halo_Lab.apk'
    shutil.copyfile(apk,lab)
    lab_digest = hashlib.sha256(lab.read_bytes()).hexdigest()
    with zipfile.ZipFile(lab) as archive:
        manifest = archive.read('AndroidManifest.xml')
        if lab_id.encode('utf-16le') not in manifest and lab_id.encode() not in manifest:
            raise RuntimeError('The laboratory must have an isolated package ID')
    with destination.open('rb') as file:
        digest = hashlib.file_digest(file, 'sha256').hexdigest()
    report = {'apk_built': True, 'lab_id':lab_id, 'lab_sha256':lab_digest, 'application_id': APP_ID, 'upstream': PIN, 'apk_sha256': digest,
              'phone_installed': False, 'gameplay_verified': False}
    (out / 'build_report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report, indent=2))
    return 0


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--fetch', action='store_true')
    parser.add_argument('--setup', action='store_true')
    try:
        sys.exit(main(parser.parse_args()))
    except (RuntimeError, subprocess.CalledProcessError) as error:
        print(str(error), file=sys.stderr)
        sys.exit(1)
