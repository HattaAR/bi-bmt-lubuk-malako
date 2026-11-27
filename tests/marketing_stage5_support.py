"""Fully fictional portfolios: large/small, overlapping review, same/empty labels."""
def install_fixture(h):
    rows=[('L','2000','1000','0',0,0)]*8+[
        ('L','2000','1000','100',0,0),('KL','2000','1000','200',0,0),('D','2000','1000','0',0,0),
        ('M','2000','1000','300',0,1),('L','2000','1000','0',0,1),
        ('L','200','100','50',1,0),('KL','200','100','25',1,0),('M','200','100','0',1,1),('OTHER','200','0','0',1,1),
        ('L','200','0','0',0,0),('OTHER','200','200','20',0,1),('L','200','0','0',0,1)]
    stored=h.portfolio(rows)
    with h.factory() as c:
        with c.cursor() as q:
            q.execute('SELECT active_fact_id FROM fact_pembiayaan_aktif WHERE dataset_version_id=%s ORDER BY active_fact_id',(stored['dataset'],))
            facts=[r['active_fact_id'] for r in q.fetchall()];stored['facts']=facts
            for code,label in (('EMPTY_LABEL',''),('UNMAPPED','Kode belum dipetakan')):
                q.execute('INSERT INTO dim_marketing(reference_dataset_version_id,marketing_code,marketing_name) VALUES(%s,%s,%s)',(stored['reference'],code,label))
                stored['marketing'].append(q.lastrowid)
            for index,m in ((17,2),(18,2),(19,3)):
                q.execute('UPDATE fact_pembiayaan_aktif SET marketing_id=%s WHERE active_fact_id=%s',(stored['marketing'][m],facts[index]))
            q.execute("UPDATE dim_marketing SET mapping_status='unmapped' WHERE marketing_id=%s",(stored['marketing'][3],))
            q.execute('UPDATE dataset_versions SET report_name=%s WHERE dataset_version_id=%s',('Portofolio sintetis — tahap kelima',stored['dataset']))
        c.commit()
    return stored
