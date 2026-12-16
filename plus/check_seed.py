from harness import *
from pymysql.constants import CLIENT
import pymysql
db=pymysql.connect(host='127.0.0.1',port=13386,user='root',password=secret('db'),database='w15',charset='utf8mb4',autocommit=False,client_flag=CLIENT.MULTI_STATEMENTS)
try:
    for repeat in range(2):
        counts=[]
        for sql in sorted((B/'src/main/resources/db/plus').glob('R__*.sql')):
            with db.cursor() as c:
                data=sql.read_text(encoding='utf-8')
                c.execute(data)
                rows=max(0,c.rowcount)
                while c.nextset(): rows+=max(0,c.rowcount)
                counts.append(rows)
                print(repeat,sql.name,rows)
        if repeat==1:assert sum(counts)==0
    with db.cursor() as c:
        for t in ('personnel','work_item','diagram_version','calendar_event','equipment','doc_node','operation_system','ict_box','approval_doc'):
            c.execute('SELECT count(*) FROM '+t)
            print(t,c.fetchone()[0])
finally:db.rollback();db.close()
