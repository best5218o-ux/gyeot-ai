import os,sys,json,re,xlrd,openpyxl
D=sys.argv[1];out=[];stat={}
def rows_of(p):
    if p.endswith('.xls'):
        b=xlrd.open_workbook(p)
        for sh in b.sheets(): yield sh.name,[[str(sh.cell_value(r,c)).strip() for c in range(sh.ncols)] for r in range(sh.nrows)]
    elif p.endswith('.xlsx'):
        b=openpyxl.load_workbook(p,read_only=True,data_only=True)
        for sh in b.worksheets: yield sh.title,[[('' if v is None else str(v)).strip() for v in r] for r in sh.iter_rows(values_only=True)]
for f in sorted(os.listdir(D)):
    p=os.path.join(D,f); n0=len(out)
    try:
        for sn,R in rows_of(p):
            hz=me=st=None;hdr=None
            for i,r in enumerate(R[:30]):
                for j,v in enumerate(r):
                    vv=v.replace(' ','').replace('\n','')
                    if hz is None and re.search(r'유해.?위험요인|위험요인(파악|내용)?$|유해위험요인',vv) and '분류' not in vv and '구분' not in vv: hz=j;hdr=i
                    if me is None and re.search(r'감소대책|개선대책|안전대책|현재안전조치|감소방안',vv): me=j
                    if st is None and re.search(r'세부작업|작업공종|공종|작업내용|단위작업|작업단계|세부공정',vv): st=j
                if hz is not None and me is not None: break
            if hz is None or me is None: continue
            # 위험요인 설명 열: 머리글이 위험/상황/결과인 열 가운데 글이 가장 긴 열
            cand=set([hz])
            for i2 in range(max(0,hdr-2),min(len(R),hdr+3)):
                for j,v in enumerate(R[i2]):
                    vv=v.replace(' ','').replace('\n','')
                    if j!=me and j!=st and re.search(r'위험|상황|결과|내용',vv) and not re.search(r'감소|대책|등급|성|빈도|강도|가능',vv): cand.add(j)
            body=R[hdr+1:]
            def ml(j): 
                L=[len(r[j]) for r in body if j<len(r) and r[j]]
                return sum(L)/max(1,len(L))
            hz=max(cand,key=ml)
            last_st=''
            for r in R[hdr+1:]:
                if len(r)<=max(hz,me): continue
                h=r[hz];m=r[me]
                if st is not None and st<len(r) and r[st]: last_st=r[st]
                if len(h)<6 or not m: continue
                out.append({'file':f,'sheet':sn,'step':last_st,'hazard':h,'measure':m})
    except Exception as e: stat[f]='ERR '+str(e)[:60];continue
    stat[f]=len(out)-n0
json.dump(out,open(sys.argv[2],'w'),ensure_ascii=False)
for k,v in stat.items(): print(v,'|',k[:50])
print('total',len(out))
