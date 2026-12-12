"""Read-only verification of the retained procurement research extension."""
import hashlib
import json
import sqlite3
import sys
from pathlib import Path

p = Path(sys.argv[1]).resolve()
c = sqlite3.connect(p.as_uri() + '?mode=ro', uri=True)
assert c.execute('PRAGMA integrity_check').fetchone() == ('ok',)
assert not c.execute('PRAGMA foreign_key_check').fetchall()
assert c.execute('SELECT count(*) FROM procurement_shard_readback').fetchone()[0] == 34
assert c.execute('SELECT count(*) FROM procurement_observation_locator').fetchone()[0] == 33670
assert c.execute('SELECT sum(observation_count),sum(reviewed_supplier_observations) FROM procurement_label_year_counts').fetchone() == (33670, 4658)
for path, digest, size, count in c.execute('SELECT * FROM procurement_shard_readback ORDER BY path'):
    payload = c.execute('SELECT payload FROM retained_collection_documents WHERE path=?', (path,)).fetchone()[0]
    assert hashlib.sha256(payload).hexdigest() == digest and len(payload) == size
    records = json.loads(payload)['records']
    assert len(records) == count
    actual = c.execute('SELECT observation_id,source_row_id,array_index FROM procurement_observation_locator WHERE shard_path=? ORDER BY array_index', (path,)).fetchall()
    assert actual == [(r['id'],r['sourceRowId'],i) for i,r in enumerate(records)]
assert not c.execute('SELECT 1 FROM procurement_observation_locator l JOIN tender_observations t USING(observation_id) WHERE l.source_row_id<>t.source_row_id LIMIT 1').fetchone()
assert not c.execute('SELECT 1 FROM supplier_associations s LEFT JOIN procurement_observation_locator l ON l.observation_id=s.observation_id AND l.source_row_id=s.source_row_id WHERE l.observation_id IS NULL LIMIT 1').fetchone()
print('PASS: retained shard bytes, locators, exact supplier keys, count reconciliation and database integrity')
