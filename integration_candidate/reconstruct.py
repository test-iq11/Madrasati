"""Rebuild the exact reviewed R17 source tree from the pinned base and delta.

The delta is the complete set of changed source files, not a runtime patch.
Validate transport, every file hash and archive paths before writing output.
"""
import base64, hashlib, io, json, sys, zipfile
from pathlib import Path, PurePosixPath

root = Path(sys.argv[1]).resolve()
delta_dir = root / 'integration_candidate'
expected = '6b36bbcd222f7f0f2a93b28e13a1bb27cec8ffa9124afb07ec70416600fb5bd9'
parts = [delta_dir / f'part-{i:05d}.b64' for i in range(0, 2722, 150)]
assert all(p.is_file() for p in parts), 'Missing source delta part'
payload = base64.b64decode(''.join(p.read_text(encoding='ascii').strip() for p in parts), validate=True)
assert hashlib.sha256(payload).hexdigest() == expected, 'Source delta SHA-256 mismatch'
def read_archive(z):
    result = {}
    for info in z.infolist():
        if info.is_dir():
            continue
        name = info.filename
        path = PurePosixPath(name)
        if path.is_absolute() or '..' in path.parts or chr(92) in name or name in result:
            raise ValueError(f'Invalid archive entry {name}')
        result[name] = z.read(info)
    return result
with zipfile.ZipFile(root / 'madrasati-flutter-v1.4.6.zip') as z:
    source = read_archive(z)
with zipfile.ZipFile(io.BytesIO(payload)) as z:
    delta = read_archive(z)
manifest = json.loads(delta.pop('manifest.json'))
for name in manifest['removed']:
    source.pop(name, None)
for name, data in delta.items():
    assert name.startswith('source/'), name
    source[name[len('source/'):]] = data
hashes = manifest['sha256']
assert set(source) == set(hashes), f'Source file set mismatch: {sorted(set(source)^set(hashes))}'
mismatches = [name for name in hashes if hashlib.sha256(source[name]).hexdigest() != hashes[name]]
assert not mismatches, f'Pinned base or replacement mismatch: {mismatches}'
out = root / 'madrasati-flutter-v1.4.8.zip'
with zipfile.ZipFile(out, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for name in sorted(source):
        z.writestr(name, source[name])
with zipfile.ZipFile(out) as z:
    assert z.testzip() is None
print(f'R17 source verified: {len(source)} files; {len(delta)} changed files; SHA-256 manifest matched.')
