"""Optional source installment column. No DDL runs at import or from the UI."""
def has_installment_column(cursor):
    cursor.execute("""SELECT DATA_TYPE,COLUMN_TYPE,IS_NULLABLE,NUMERIC_PRECISION,NUMERIC_SCALE
        FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE()
        AND TABLE_NAME='fact_pembiayaan_aktif' AND COLUMN_NAME='source_installment_principal'""")
    found=cursor.fetchone()
    if found and (found['DATA_TYPE']!='decimal' or found['IS_NULLABLE']!='YES'
            or found['NUMERIC_PRECISION']!=20 or found['NUMERIC_SCALE']!=2):
        raise ValueError('Kolom angsuran existing tidak sesuai; tinjau skema sebelum digunakan.')
    return bool(found)


def apply_installment_schema(connection):
    """Explicit operator operation; DDL autocommits. Never backfills facts."""
    with connection.cursor() as cursor:
        if has_installment_column(cursor):return False
        cursor.execute('ALTER TABLE fact_pembiayaan_aktif ADD COLUMN source_installment_principal DECIMAL(20,2) NULL DEFAULT NULL')
    return True
