#!/usr/bin/env python3
"""Build hash-pinned dependencies into a private prefix before offline work."""
import argparse
import hashlib
import json
import pathlib
import subprocess
import tarfile
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prefix', type=pathlib.Path, default=ROOT / '.blocksmith/deps')
    parser.add_argument('--cache', type=pathlib.Path, default=ROOT / '.blocksmith/downloads')
    parser.add_argument('--offline', action='store_true', help='require cached archives')
    parser.add_argument('--frameworks', action='store_true', help='also install GoogleTest and Catch2')
    parser.add_argument('--jobs', type=int, default=2)
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error('--jobs must be positive')
    prefix, cache = args.prefix.resolve(), args.cache.resolve()
    cache.mkdir(parents=True, exist_ok=True)
    lock = json.loads((ROOT / 'sources/dependencies.lock.json').read_text())
    for name in ['zlib'] + (['GoogleTest', 'Catch2'] if args.frameworks else []):
        row = lock['dependencies'][name]
        archive = cache / f'{name}-{row["version"]}.tar.gz'
        if not archive.exists():
            if args.offline:
                parser.error(f'cached archive missing: {archive}')
            with urllib.request.urlopen(row['source_url'], timeout=60) as response:
                data = response.read()
            if hashlib.sha256(data).hexdigest() != row['source_sha256']:
                raise RuntimeError(f'{name}: downloaded archive hash mismatch')
            archive.write_bytes(data)
        if hashlib.sha256(archive.read_bytes()).hexdigest() != row['source_sha256']:
            raise RuntimeError(f'{name}: cached archive hash mismatch')
        source = cache / f'{name}-{row["version"]}-source'
        source.mkdir(exist_ok=True)
        with tarfile.open(archive) as bundle:
            # These source distributions contain regular files/directories only.
            for member in bundle.getmembers():
                target = (source / member.name).resolve()
                if not target.is_relative_to(source.resolve()) or not (member.isfile() or member.isdir()):
                    raise RuntimeError(f'unsafe archive member: {member.name}')
            bundle.extractall(source)
        roots = [path for path in source.iterdir() if path.is_dir()]
        if len(roots) != 1:
            raise RuntimeError(f'{name}: unexpected source layout')
        build = cache / f'{name}-{row["version"]}-build'
        options = ['-DCMAKE_BUILD_TYPE=Release', f'-DCMAKE_INSTALL_PREFIX={prefix}']
        if name == 'Catch2':
            options += ['-DCATCH_BUILD_TESTING=OFF']
        if name == 'GoogleTest':
            options += ['-DBUILD_GMOCK=OFF']
        subprocess.run(['cmake', '-S', str(roots[0]), '-B', str(build), *options], check=True)
        subprocess.run(['cmake', '--build', str(build), '--parallel', str(args.jobs)], check=True)
        subprocess.run(['cmake', '--install', str(build)], check=True)
        print(f'{name} {row["version"]}: installed in {prefix}', flush=True)
    print(f'Configure the course with -DCMAKE_PREFIX_PATH={prefix}')


if __name__ == '__main__':
    main()
