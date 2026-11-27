"""Synthetic real-launcher reproduction of same-tab logout/login only."""
import argparse
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
OUTPUT=ROOT/'docs/screenshots/relogin-fix'
SECRET=ROOT/'tests/.relogin-secret.json'

def base():
    from scripts import refresh_session_fixture as fixture
    fixture.OUTPUT,fixture.SECRET=OUTPUT,SECRET
    return fixture

def prepare():
    base().prepare()
    path=OUTPUT/'fixture.json';cfg=json.loads(path.read_text());cfg['port']=8551
    path.write_text(json.dumps(cfg))

def serve():
    from bmt_server.sessions import REGISTRY
    original=REGISTRY.exchange
    def traced(raw,grant):
        record=REGISTRY.grants.get(REGISTRY.key(grant))
        # Booleans only: never store raw or hashed cookies/grants/identities.
        row=dict(grant_present=record is not None,
                 cookie_matches_grant=bool(record and REGISTRY.key(raw)==record[0]))
        token=original(raw,grant);row['accepted']=bool(token);row['status']=200 if token else 403
        with (OUTPUT/'endpoint.jsonl').open('a') as file:file.write(json.dumps(row)+'\n')
        return token
    REGISTRY.exchange=traced
    base().serve()

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=['prepare','serve','finalize'])
    action=parser.parse_args().action
    base().base().finalize() if action=='finalize' else globals()[action]()
