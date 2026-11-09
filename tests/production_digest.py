"""Local read-only content digest. Prints no rows, identities, or credentials."""
import hashlib
import json
from src.database.connection import get_connection
from src.database.check_connection import EXPECTED_TABLES

def digest():
    h = hashlib.sha256()
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ')
            cursor.execute('START TRANSACTION READ ONLY')
            for table in sorted(EXPECTED_TABLES):
                cursor.execute('SELECT * FROM ' + table)
                rows = sorted(json.dumps(row, sort_keys=True, default=str) for row in cursor.fetchall())
                h.update((table + '\n' + '\n'.join(rows)).encode())
        conn.rollback()
    return h.hexdigest()

if __name__ == '__main__':
    print(digest())
