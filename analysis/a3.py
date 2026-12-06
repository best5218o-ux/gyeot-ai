import pandas as pd,numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.model_selection import StratifiedKFold
from sklearn.metrics import roc_auc_score
from sklearn.metrics.pairwise import cosine_similarity
import re
al=pd.read_pickle('all.pkl')
# strip outcome words from 개요 to mimic a work plan
def plan(t): 
    t=re.split(r'중 |하던 중|하다가|도중',t)[0]
    return t
al['계획']=al['개요'].apply(plan)
docs=(al['작업상황']+' '+al['기인물']+' '+al['개요']).values
q=(al['작업상황']+' '+al['기인물']+' '+al['계획']).values
y=al['개입가능'].astype(int).values
skf=StratifiedKFold(5,shuffle=True,random_state=7); P=np.zeros(len(y))
for tr,te in skf.split(docs,y):
    v=TfidfVectorizer(analyzer='char_wb',ngram_range=(2,3),min_df=2,sublinear_tf=True); D=v.fit_transform(docs[tr]); Q=v.transform(q[te])
    S=cosine_similarity(Q,D)
    for i,row in enumerate(S):
        idx=np.argpartition(-row,30)[:30]; w=row[idx]
        P[te[i]]=(w*y[tr][idx]).sum()/(w.sum()+1e-9)
print('kNN30 AUC (계획문 질의)',round(roc_auc_score(y,P),3),'n',len(y),'base',round(y.mean(),3))
for th in [0.3,0.5]:
    pr=P>=th; print(th,'flag',pr.mean().round(3),'precision',y[pr].mean().round(3),'recall',(pr&(y==1)).sum()/y.sum())
al['plan']=al['계획']
al.to_pickle('all2.pkl')
