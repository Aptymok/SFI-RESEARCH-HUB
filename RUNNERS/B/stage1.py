"""Verify the public dataset identity before any B-EMP-001 descriptive work.

This is acquisition readiness, not an analysis or a scientific outcome. It does
not extract participant records, generate episodes, or assign evaluator labels.
"""
from __future__ import annotations

import hashlib
from pathlib import Path, PurePosixPath
from zipfile import ZipFile, BadZipFile

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_ARCHIVE = ROOT / 'local_data' / 'B_EMP_001' / 'Data.zip'
PUBLISHER_SHA256 = 'd22a9f0a6bd39c7c7c0cc0c99e67f1eb12e7d0066758077a2ca895a578486e0f'
PUBLISHER_SIZE = 360049
SOURCE = {
    'doi': '10.17632/ng33vg479n.1',
    'source_article': '10.1016/j.dib.2023.108884',
    'publisher': 'Mendeley Data',
    'title': 'Experimental data on trial-by-trial AI assistance, feedback, human confidence and decisions during an AI-assisted decision-making chess puzzle task',
    'authors': ['Leah Chong', 'Guanglu Zhang', 'Kosa Goucher-Lambert', 'Kenneth Kotovsky', 'Jonathan Cagan'],
    'version': 1,
    'license': 'CC BY 4.0',
    'license_url': 'https://creativecommons.org/licenses/by/4.0/',
    'landing_url': 'https://data.mendeley.com/datasets/ng33vg479n/1',
    'metadata_url': 'https://data.mendeley.com/public-api/datasets/ng33vg479n/files?folder_id=root&version=1&$start=0&$limit=1000',
    'download_url': 'https://data.mendeley.com/public-files/datasets/ng33vg479n/files/f882d424-5efd-4cf7-9e8d-6ab2d4cc1847/file_downloaded',
    'publisher_file_id': 'f882d424-5efd-4cf7-9e8d-6ab2d4cc1847',
    'expected_bytes': PUBLISHER_SIZE,
    'expected_sha256': PUBLISHER_SHA256,
}


def inspect_archive(path: Path) -> dict:
    """Verify exact publisher bytes, ZIP directory and member CRCs; emit no rows."""
    if not path.is_file():
        raise ValueError('Publisher archive missing; retrieve exact V1 file and verify publisher SHA-256')
    with path.open('rb') as source:
        payload = source.read(PUBLISHER_SIZE + 1)
    if len(payload) != PUBLISHER_SIZE:
        raise ValueError('Archive byte length differs from publisher metadata')
    # Read the verified bytes, not the mutable source path, for subsequent ZIP checks.
    digest = hashlib.sha256(payload).hexdigest()
    if digest != PUBLISHER_SHA256:
        raise ValueError('Archive SHA-256 differs from publisher metadata')
    from io import BytesIO
    try:
        with ZipFile(BytesIO(payload)) as archive:
            members = [m for m in archive.infolist() if not m.is_dir()]
            if any(PurePosixPath(m.filename).is_absolute()
                   or '..' in PurePosixPath(m.filename).parts
                   or '\\' in m.filename for m in members):
                raise ValueError('Unsafe archive member')
            if len({m.filename for m in members}) != len(members):
                raise ValueError('Duplicate archive members')
            if archive.testzip() is not None:
                raise ValueError('Corrupt archive member')
            csv_members = [m for m in members if m.filename.lower().endswith('.csv')]
            if len(csv_members) != 100:
                raise ValueError('CSV inventory does not match published 100 participants')
    except BadZipFile as error:
        raise ValueError('Publisher file is not a valid ZIP') from error
    return {
        'status': 'SOURCE_BYTES_VERIFIED_NOT_ANALYZED',
        'observed_bytes': len(payload),
        'observed_sha256': digest,
        'csv_members': len(csv_members),
        'archive_members': len(members),
        'analysis_status': 'NOT_EXECUTED',
        'source': SOURCE,
    }
