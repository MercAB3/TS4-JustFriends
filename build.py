"""Build the mod. Needs Python 3.7, the version the game uses.

    py -3.7 build.py
    py -3.7 build.py --install "C:/Users/you/Documents/Electronic Arts/The Sims 4/Mods"
"""
import argparse
import pathlib
import py_compile
import shutil
import sys
import tempfile
import zipfile

ROOT = pathlib.Path(__file__).resolve().parent
NAME = 'MercAB3_Partner Fix.ts4script'


def main():
    parser = argparse.ArgumentParser(description='Build Partner Fix.')
    parser.add_argument('--install', metavar='MODS_FOLDER', help='also copy the mod to this folder')
    args = parser.parse_args()
    if sys.version_info[:2] != (3, 7):
        sys.exit('Python 3.7 is required, this is {}.{}.'.format(*sys.version_info[:2]))
    dist = ROOT / 'dist'
    dist.mkdir(exist_ok=True)
    mod = dist / NAME
    with tempfile.TemporaryDirectory() as temp, zipfile.ZipFile(str(mod), 'w') as archive:
        for source in sorted((ROOT / 'src').glob('*.py')):
            compiled = pathlib.Path(temp) / (source.stem + '.pyc')
            py_compile.compile(str(source), str(compiled), dfile=source.name, doraise=True, optimize=2)
            archive.write(str(compiled), compiled.name)
    with zipfile.ZipFile(str(dist / 'MercAB3_Partner_Fix.zip'), 'w', zipfile.ZIP_DEFLATED) as release:
        release.write(str(mod), NAME)
    print('Built', mod)
    if args.install:
        target = pathlib.Path(args.install)
        if not target.is_dir():
            sys.exit('Folder not found: {}'.format(target))
        shutil.copy2(str(mod), str(target / NAME))
        print('Installed to', target)


if __name__ == '__main__':
    main()
