# 작업문장 분류기: 학습(A1+A2 800문장) → 브라우저용 가중치(model.json) 내보내기
import json,numpy as np,sys
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import cross_val_predict, StratifiedKFold
A=json.load(open('analysis/sentences/trainA1.json'))+json.load(open('analysis/sentences/trainA2.json'))+json.load(open('analysis/sentences/trainA3.json'))
X=[a['q'] for a in A]; y=np.array([a['y'] for a in A])
v=TfidfVectorizer(analyzer='char_wb',ngram_range=(2,4),min_df=2,sublinear_tf=True); M=v.fit_transform(X)
m=LogisticRegression(C=3,max_iter=3000)
cv=cross_val_predict(m,M,y,cv=StratifiedKFold(5,shuffle=True,random_state=0),method='predict_proba')[:,1]
m.fit(M,y)
from sklearn.metrics import roc_auc_score
st={'n':len(X),'pos':int(y.sum()),'vocab':M.shape[1],'cv_acc':float(((cv>=.5)==y).mean()),'cv_auc':float(roc_auc_score(y,cv)),'cv_rec':float((cv[y==1]>=.5).mean()),'cv_spec':float((cv[y==0]<.5).mean())}
# 범주 모델(2인 문장만)
P=[a for a in A if a['y']==1]; cats=sorted(set(a['cat'] for a in P))
Mc=v.transform([a['q'] for a in P]); yc=[cats.index(a['cat']) for a in P]
mc=LogisticRegression(C=10,max_iter=5000); cvc=cross_val_predict(mc,Mc,yc,cv=StratifiedKFold(5,shuffle=True,random_state=0)); st['cat_cv_acc']=float((cvc==np.array(yc)).mean()); mc.fit(Mc,yc)
voc=v.vocabulary_; G={}
for g,i in voc.items(): G[g]=[round(float(v.idf_[i]),3),round(float(m.coef_[0][i]),3)]+[round(float(c),2) for c in mc.coef_[:,i]]
json.dump({'b':round(float(m.intercept_[0]),4),'cats':cats,'cb':[round(float(c),3) for c in mc.intercept_],'g':G,'stat':st},open('model.json','w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
json.dump(st,open('analysis/clf_stat.json','w'),indent=1); print(st,cats)
import pickle; pass
for f in sys.argv[1:]:
    S=json.load(open(f)); p=m.predict_proba(v.transform([s['q'] for s in S]))[:,1]
    json.dump([dict(s,p=round(float(pp),4)) for s,pp in zip(S,p)],open('analysis/py_'+f.split('/')[-1],'w'),ensure_ascii=False)
