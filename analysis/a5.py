import pandas as pd,numpy as np,re
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import roc_auc_score
from sklearn.metrics.pairwise import cosine_similarity
al=pd.read_pickle('all2.pkl')
al['yr']=al['개요'].str.extract(r'(20\d\d)년')[0].astype(float)
print(al['yr'].value_counts().sort_index().to_dict(), 'no-year',al['yr'].isna().sum())
docs=(al['작업상황']+' '+al['기인물']+' '+al['개요']).values
q=(al['작업상황']+' '+al['기인물']+' '+al['plan']).values
y=al['개입가능'].astype(int).values
tr=np.where(al['yr']<=2021)[0]; te=np.where(al['yr']>=2022)[0]
v=TfidfVectorizer(analyzer='char_wb',ngram_range=(2,3),min_df=2,sublinear_tf=True); D=v.fit_transform(docs[tr]); S=cosine_similarity(v.transform(q[te]),D)
P=np.array([(r[np.argpartition(-r,30)[:30]]*y[tr][np.argpartition(-r,30)[:30]]).sum()/(r[np.argpartition(-r,30)[:30]].sum()+1e-9) for r in S])
yt=y[te]; print('시간분할 train',len(tr),'test',len(te),'AUC',round(roc_auc_score(yt,P),3),'base',round(yt.mean(),3))
for th in [0.3,0.5]:
    pr=P>=th; print(th,'flag',round(pr.mean(),3),'prec',round(yt[pr].mean(),3),'recall',round((pr&(yt==1)).sum()/yt.sum(),3))
