import json,time
from collections import Counter
from datetime import datetime,timedelta,timezone
from shopgoodwill import Shopgoodwill
import ending_soon_digest as e
s=Shopgoodwill(None); c=json.load(open('config.watches.json'))
now=datetime.now(timezone.utc); cut=now+timedelta(hours=32)
for n,q in c['saved_queries'].items():
    r=s.get_query_results(q,max_pages=2); print(n,r[0].get('itemCount'),Counter(i['catFullName'] for i in r)); time.sleep(4)
A=e.collect_matches(s,c['saved_queries'],now,cut,{},True,60); time.sleep(4)
B=e.collect_matches(s,c['saved_queries'],now,cut,{},True,60,c['skip_title_regex'],c['keep_title_regex'])
print('all',len(A),Counter(m['query'] for m in A),'kept',len(B),Counter(m['query'] for m in B),'dups',len(B)-len({m['item_id'] for m in B}))
k={m['item_id'] for m in B}
print('html bytes',len(e.build_email_html(B,now,'Watches',True)), 'last', B[-1]['end_dt'], cut)
D=[m for m in A if m['item_id'] not in k]
print('--dropped'); [print(m['title']) for m in D[::max(1,len(D)//25)]]
print('--kept'); [print(m['price'],m['title']) for m in B[::max(1,len(B)//45)]]
