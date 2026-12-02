"""Extract byte-identical baseline and working trees from the supplied archive."""
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
ROOT=Path(__file__).resolve().parent
ARCHIVE=ROOT/'sources/study_archive.zip'
EXPECTED='edf8ad809fee2bf4299cbb05151fd17e3e36225d71d3d9708580030ee126abb1'
def main():
    assert sha256(ARCHIVE.read_bytes()).hexdigest()==EXPECTED,'Source archive checksum mismatch'
    for name in ['repro_base','repro_work']:
        target=ROOT/name
        if target.exists():
            raise FileExistsError(f'{target} already exists. Use a new extraction folder for a fresh replay.')
        with ZipFile(ARCHIVE) as z:
            z.extractall(target)
    print('Baseline and working trees extracted without source modifications.',flush=True)
if __name__=='__main__':main()
