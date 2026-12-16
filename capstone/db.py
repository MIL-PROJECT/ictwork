from lab import *
def query(sql,args=None):
    with conn() as db:
        with db.cursor() as c:
            c.execute(sql,args); return c.fetchall()
if __name__=='__main__':
    for tbl in ['account','department','personnel','work_type','work_request','work_item','role_assignment','request_target']:
        try: print(tbl,' '.join(x[0]+('*' if x[2]=='NO' and x[4]==None else '') for x in query('describe '+tbl)))
        except: print(tbl,'absent')
    print([x[0] for x in query('show tables') if 'target' in x[0] or 'type' in x[0]])