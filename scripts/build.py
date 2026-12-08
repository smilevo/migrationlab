"""Export only validated, non-personal data and build the static site."""
import json, re, sqlite3, sys
dbp, tpl, outdir = sys.argv[1:]
db=sqlite3.connect(dbp)
sig=lambda s:[l.strip() for l in s.split('\n') if l.strip()]
lib=lambda s:s.removesuffix(':xxx')
pairs=[]
for rid,f,t,n in db.execute("select ID,FromLibrary,ToLibrary,cast(Frequency as int) from MigrationRules where isVaild='1' order by 4 desc").fetchall():
    maps={}
    for fc,tc in db.execute("""select FromCode,ToCode from MigrationMapping where MigrationRuleID=? and MigrationMappingID in
        (select MigrationMappingID from MappingConfident where isVaildMapping='1') order by cast(MigrationMappingID as int)""",(rid,)):
        ev=db.execute("""select r.AppLink,s.CommitID from MigrationSegments s join Repositories r using(AppID)
            where s.MigrationRuleID=? and s.FromCode=? and s.ToCode=? order by 1,2""",(rid,fc,tc)).fetchall()
        by_repo={}
        for link,sha in ev:
            sha=sha.split("_")[-1]
            if re.fullmatch(r'https://github\.com/[\w.-]+/[\w.-]+',link) and re.fullmatch(r'[0-9a-f]{40}',sha): by_repo.setdefault(link,sha)
        m={"from":sig(fc),"to":sig(tc)}
        if by_repo: m["repos"]=len(by_repo); m["commits"]=[f"{l}/commit/{s}" for l,s in list(by_repo.items())[:3]]
        maps[(fc,tc)]=m
    a,b=lib(f),lib(t)
    slug=re.sub(r'[^a-z0-9]+','-',(a.split(':')[-1]+'-'+b.split(':')[-1]).lower())
    if any(p["id"]==slug for p in pairs): slug+=f"-{rid}" 
    pairs.append({"id":slug,"from":a,"to":b,"seen":n,"maps":list(maps.values())})
assert len({p["id"] for p in pairs})==len(pairs)
blob=json.dumps(pairs,ensure_ascii=False,separators=(',',':'))
assert not re.search(r'[\w.+-]+@[\w-]+\.[A-Za-z]{2,}',blob), "email-like text in export"
names={n.strip().lower() for (n,) in db.execute("select DeveloperName from AppCommits union select developerName from WhoDidMigration") if n and len(n.strip())>7 and ' ' in n.strip()}
low=blob.lower()
print("developer full names found in export:",[n for n in names if n in low])
open(f"{outdir}/data.json","w").write(blob)
html=open(tpl).read()
open(f"{outdir}/index.html","w").write(html.replace('/*DATA*/[]',blob.replace('</','<\\/')))
n=sum(len(p["maps"]) for p in pairs)
print(len(pairs),"pairs",n,"mappings",sum('commits' in m for p in pairs for m in p["maps"]),"with commit links",len(blob),"bytes")
for p in pairs: print(f'  {p["id"]:32} seen {p["seen"]:4} maps {len(p["maps"])}')
