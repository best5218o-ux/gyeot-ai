import asyncio,sys,json
from playwright.async_api import async_playwright
url,src,out=sys.argv[1],sys.argv[2],sys.argv[3]
S=json.load(open(src,encoding='utf-8'))
async def main():
    res=[]
    async with async_playwright() as p:
        b=await p.chromium.launch(); pg=await b.new_page(); await pg.goto(url)
        await pg.wait_for_function("document.querySelector('#status').textContent.includes('준비됨')",timeout=120000)
        for it in S:
            await pg.fill('#q',it['q']); await pg.select_option('#sit','auto'); await pg.fill('#obj',''); await pg.fill('#ppl','1'); await pg.click('button.pri[type=submit]'); await pg.wait_for_timeout(120)
            tag=await pg.inner_text('#vtag'); sub=await pg.inner_text('#vsub')
            res.append(dict(it,tag=tag,sub=sub))
        await b.close()
    json.dump(res,open(out,'w',encoding='utf-8'),ensure_ascii=False,indent=1)
    lab=lambda r:r.get('label') or ('2인' if r.get('y')==1 else '단독')
    P=[r for r in res if lab(r)=='2인']; N=[r for r in res if lab(r)=='단독']
    tp=sum(r['tag']=='단독 수행 불가' for r in P); tn=sum(r['tag']=='2인 기준 해당 없음' for r in N); mid=sum(r['tag']=='조건부 단독' for r in res)
    print(f"2인 {tp}/{len(P)}  단독 {tn}/{len(N)}  전체 {tp+tn}/{len(res)}  조건부 {mid}")
    for g in sorted(set(r.get('group','') for r in res)-{''}):
        G=[r for r in res if r.get('group')==g]; print('  ',g,sum((lab(r)=='2인' and r['tag']=='단독 수행 불가') or (lab(r)=='단독' and r['tag']=='2인 기준 해당 없음') for r in G),'/',len(G),'| 불가',sum(r['tag']=='단독 수행 불가' for r in G),'조건부',sum(r['tag']=='조건부 단독' for r in G))
    for r in res:
        ok=(lab(r)=='2인' and r['tag']=='단독 수행 불가') or (lab(r)=='단독' and r['tag']=='2인 기준 해당 없음')
        if not ok: print(' X',lab(r),'|',r.get('cat'),'|',r['q'][:70],'|',r['tag'],'|',r['sub'][:60])
asyncio.run(main())
