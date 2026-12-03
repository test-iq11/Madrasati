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



# R18: apply the exact locally reviewed patch after verifying the R17 manifest.
# The complete resulting tree must match the reviewed local candidate.
import subprocess, tempfile
patch = delta_dir / 'r18.py'
assert hashlib.sha256(patch.read_bytes()).hexdigest() == '85fe54bc0ca5501e5b4d3efed252ef1ffeaf6f0cf4459648362006aee580d4cd', 'R18 patch transport mismatch'
with tempfile.TemporaryDirectory(prefix='madrasati-r18-') as tmp:
    work = Path(tmp)
    with zipfile.ZipFile(out) as z:
        z.extractall(work)
    subprocess.run([sys.executable, str(patch), str(work)], check=True)
    entries = sorted((p.relative_to(work).as_posix(), hashlib.sha256(p.read_bytes()).hexdigest())
                     for p in work.rglob('*') if p.is_file() and '__pycache__' not in p.parts)
    digest = hashlib.sha256(''.join(f'{name}\t{sha}\n' for name, sha in entries).encode()).hexdigest()
    assert len(entries) == 509 and digest == '283c2e5ad3e1402101b61e208d86efc09b590ac189aa7514dc5598591fcd138e', f'R18 source tree mismatch: {len(entries)} {digest}'
    replacement = out.with_suffix('.tmp')
    with zipfile.ZipFile(replacement, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for name, _ in entries:
            z.write(work / name, name)
    with zipfile.ZipFile(replacement) as z:
        assert z.testzip() is None
    replacement.replace(out)
print('R18 verified: 509 source files; requested removal and Arabic fraction fix included.')



# R19: correct strongly typed test fixtures without weakening assertions.
patch = delta_dir / 'r19.py'
assert hashlib.sha256(patch.read_bytes()).hexdigest() == '677beca6152d1854e20b812fc5f85f9c5de61a9d74501ce834765ac09993ff96', 'R19 patch transport mismatch'
with tempfile.TemporaryDirectory(prefix='madrasati-r19-') as tmp:
    work = Path(tmp)
    with zipfile.ZipFile(out) as z:
        z.extractall(work)
    subprocess.run([sys.executable, str(patch), str(work)], check=True)
    entries = sorted((p.relative_to(work).as_posix(), hashlib.sha256(p.read_bytes()).hexdigest())
                     for p in work.rglob('*') if p.is_file() and '__pycache__' not in p.parts)
    digest = hashlib.sha256(''.join(f'{name}\t{sha}\n' for name, sha in entries).encode()).hexdigest()
    assert len(entries) == 509 and digest == 'fc1c4c3054873b2ae648f6925561358cc6080a5b7f693ccd99cd528025415f73', f'R19 source tree mismatch: {len(entries)} {digest}'
    replacement = out.with_suffix('.tmp')
    with zipfile.ZipFile(replacement, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for name, _ in entries:
            z.write(work / name, name)
    with zipfile.ZipFile(replacement) as z:
        assert z.testzip() is None
    replacement.replace(out)
print('R19 verified: 509 source files; all R18 functionality retained.')



# R20: remove the two unused shown names reported by Flutter analysis.
# Preserve the original warning gate, native type adapters and all tests.
with tempfile.TemporaryDirectory(prefix='madrasati-r20-') as tmp:
    work = Path(tmp)
    with zipfile.ZipFile(out) as z:
        z.extractall(work)
    native = work / 'modules/card_settings/lib/native_element.dart'
    text = native.read_text(encoding='utf-8')
    old = 'as material show DataTable, DataColumn, DataRow, DataCell, WidgetStateProperty, WidgetState;'
    new = 'as material show DataTable, DataRow, WidgetStateProperty, WidgetState;'
    assert text.count(old) == 1, 'R20 import anchor mismatch'
    native.write_text(text.replace(old,new), encoding='utf-8')
    entries = sorted((p.relative_to(work).as_posix(), hashlib.sha256(p.read_bytes()).hexdigest())
                     for p in work.rglob('*') if p.is_file() and '__pycache__' not in p.parts)
    digest = hashlib.sha256(''.join(f'{name}\t{sha}\n' for name, sha in entries).encode()).hexdigest()
    assert len(entries) == 509 and digest == 'dc8285312ee1be39382be8925c07ec3f7b279eb5170534c5a8c7c0da8bf940fd', f'R20 source tree mismatch: {len(entries)} {digest}'
    replacement = out.with_suffix('.tmp')
    with zipfile.ZipFile(replacement, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for name, _ in entries:
            z.write(work / name, name)
    with zipfile.ZipFile(replacement) as z:
        assert z.testzip() is None
    replacement.replace(out)
print('R20 verified: 509 source files; unused native imports removed.')
