"""Build the secondary pages and add the navigation to index.html."""
import json, re, sqlite3, sys, os
dbp, tpl, out = sys.argv[1:]
db=sqlite3.connect(dbp)
t=open(tpl).read()
style=re.search(r'<style>.*?</style>',t,re.S).group(0)
ga=re.search(r'<!-- Google Analytics.*?</script>\n<script>.*?</script>',t,re.S).group(0)
footer=re.search(r'<footer>.*?</footer>',t,re.S).group(0)
footer=re.sub(r'<span id="stats"></span> |Data snapshot from March 2021\. | <a href="data.json" download>.*?</a>\.','',footer)

def nav(cur):
    a=lambda f,n:f'<a href="{f}"'+(' aria-current="page"' if f==cur else '')+f'>{n}</a>'
    sub=cur in('analysis.html','webservices.html')
    return ('<nav aria-label="Main">'+a("./","Search").replace('href="./"','href="./"'+(' aria-current="page"' if cur=="index.html" else ''))
      +a("library.html","Library Level")
      +f'<details{" class=\"here\"" if sub else ""}><summary>Method Level ▾</summary><div>'+a("analysis.html","Qualitative Analysis")+a("webservices.html","Web Services")+'</div></details>'
      +a("tools.html","Tools")+a("publications.html","Publications")+a("about.html","About")+'</nav>')

EXTRA='''<style>h1{margin-top:32px}.panel{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:16px 18px;margin-bottom:12px}
.panel h3{margin:0 0 6px}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:12px}.grid .panel{margin:0}
.video{width:100%;aspect-ratio:16/9;border:0;border-radius:8px}.photo{float:right;width:130px;border-radius:10px;margin:0 0 8px 14px}.panel::after{content:"";display:block;clear:both}
select{width:100%;font:14px var(--mono);padding:10px;border-radius:10px;background:var(--panel);color:var(--ink);border:1px solid var(--line)}
.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;font:13px var(--mono)}th,td{border-bottom:1px solid var(--line);padding:6px 8px;text-align:right}th:first-child,td:first-child{text-align:left}
.tag{display:inline-block;margin-right:8px;font:12px var(--mono);color:var(--dim)}.v1{color:var(--to)}.v2{color:var(--from)}
summary{cursor:pointer}pre.panel{white-space:pre-wrap;overflow-wrap:anywhere;font:13px/1.5 var(--mono)}</style>'''

def page(fn,title,body):
    open(f"{out}/{fn}","w").write(f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="author" content="Hussein Alrubaye">
<title>{title} | Migration Lab</title>
{ga.replace("location.origin+location.pathname}","location.origin+location.pathname}")}
{style}
{EXTRA}
</head>
<body>
<div class="wrap">
<header><div><b>migration.lab</b>/v2</div></header>
{nav(fn)}
<h1>{title}</h1>
{body}
{footer}
</div>
</body>
</html>
''')

def card(h,p,link,label,dl=True):
    return f'<div class="panel"><img class="photo" src="images/igor.jpg" alt="Igor Khokhlov"><h3>{h}</h3><p>{p}</p><a href="{link}"{" download" if dl else ""}>{label}</a></div>'
def rows(f):
    import csv
    return f"{sum(1 for _ in csv.reader(open(f'{out}/downloads/{f}',errors='replace'))):,} rows"
cards=[("Repositories","Open source projects used in the study. Columns: repository, language.","repositories.csv"),
 ("Library Migration","Library replacements detected across project histories, before manual validation. Columns: from, to, count.","LibraryMigration.csv"),
 ("Library Upgrade","Version upgrades over the years of development. Columns: library, library, count.","LibraryUpgrade.csv"),
 ("Library Evolution","How often each library was added or removed. Columns: library, action, count.","LibraryEvolution.csv"),
 ("Function Mapping","A sample of detected method mappings. Columns: from library, to library, from method, to method, algorithm.","MappingFun.csv")]
page("library.html","Library Migration Dataset",'<p class="lead">How libraries evolve, and which ones replace others, in open source Java projects. CSV files from the original site (2019), without header rows.</p><div class="grid">'
  +"".join(card(h,p,"downloads/"+f,f"Download CSV ({rows(f)})") for h,p,f in cards)+'</div>')

# Qualitative analysis
names=dict(db.execute("select ConfidentTypeID,ConfidentTypeName from ConfidentType"))
short=lambda s:s.removesuffix(':xxx')
rules=[]
for rid,f,to in db.execute("select ID,FromLibrary,ToLibrary from MigrationRules where isVaild='1' order by cast(Frequency as int) desc").fetchall():
    items=[]
    for mid,fc,tc,tid,status,freq in db.execute("""select m.MigrationMappingID,m.FromCode,m.ToCode,c.ConfidentTypeID,c.isVaildMapping,sum(c.ConfidentValue)
        from MigrationMapping m join MappingConfident c using(MigrationMappingID) where m.MigrationRuleID=? group by 1,2,3,4,5""",(rid,)).fetchall():
        links=[]
        for link,sha in db.execute("""select distinct r.AppLink,s.CommitID from MigrationSegments s join Repositories r using(AppID)
            where s.MigrationRuleID=? and instr(s.FromCode,?) and instr(s.ToCode,?) order by 1,2""",(rid,fc,tc)):
            sha=sha.split('_')[-1]; u=f"{link}/commit/{sha}"
            if re.fullmatch(r'https://github\.com/[\w.-]+/[\w.-]+/commit/[0-9a-f]{40}',u) and u not in links: links.append(u)
        items.append({"id":int(mid),"alg":names[tid],"s":int(status),"f":round(freq,2),"from":fc.strip(),"to":tc.strip(),"n":len(links),"c":links[:5]})
    items.sort(key=lambda x:(x["alg"],x["id"]))
    rules.append({"id":int(rid),"name":f"{short(f)} → {short(to)}","items":items})
blob=json.dumps(rules,ensure_ascii=False,separators=(',',':'))
assert not re.search(r'[\w.+-]+@[\w-]+\.[A-Za-z]{2,}',blob)
page("analysis.html","Qualitative Analysis",'''<p class="lead">Every mapping each detection algorithm proposed, with its manual verdict. This is a read-only snapshot, so mappings can no longer be voted on.</p>
<select id="rule" aria-label="Migration rule"></select><div id="out"></div>
<script>const rules='''+blob.replace('</','<\\/')+''';
const el=(t,c,x)=>{const e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e};
const sel=document.getElementById("rule"),out=document.getElementById("out"),label=["Not verified yet","Valid","Not valid"];
for(const r of rules){const o=el("option",null,r.name);o.value=r.id;sel.append(o)}
const pct=x=>isFinite(x)?x.toFixed(2)+"%":"–";
function show(){
  const r=rules.find(x=>x.id==sel.value),all=new Set(r.items.filter(i=>i.s===1).map(i=>i.id)).size,algs=[...new Set(r.items.map(i=>i.alg))];
  out.replaceChildren(el("h2",null,"Summary report"));
  const wrap=el("div","panel scroll"),tb=el("table");
  const row=(cells,t)=>{const tr=el("tr");cells.forEach(c=>tr.append(el(t||"td",null,c)));tb.append(tr)};
  row(["Algorithm","Not valid or unverified","Valid","Precision","Recall","F-measure","Accuracy"],"th");
  for(const a of algs){
    const m=r.items.filter(i=>i.alg===a),v=m.filter(i=>i.s===1).length,bad=m.length-v,p=v/m.length*100,rc=v/all*100;
    row([a,bad,v,pct(p),pct(rc),pct(2*p*rc/(p+rc)),pct(v/(all+bad)*100)]);
  }
  wrap.append(tb,el("p",null,`All verified method mappings: ${all}`));out.append(wrap,el("h2",null,`${r.items.length} proposed mappings`));
  for(const i of r.items){
    const c=el("div","card"),h=el("div","code");
    h.append(el("span","tag",i.alg),el("span","tag v"+i.s,label[i.s]),el("span","tag","Frequency: "+i.f));
    c.append(h,el("pre","code minus","- "+i.from),el("pre","code plus","+ "+i.to));
    if(i.n){const d=el("details","ev");d.append(el("summary",null,`GitHub examples (${i.n}${i.n>5?", first 5 shown":""})`));
      for(const u of i.c){const a=el("a",null,u);a.href=u;a.target="_blank";a.rel="noopener";const x=el("div");x.append(a);d.append(x)}c.append(d)}
    else c.append(el("div","ev","No example commit found for this mapping."));
    out.append(c);
  }
}
sel.onchange=()=>{history.replaceState(null,"","#rule="+sel.value);show();
  const page={page_location:location.origin+location.pathname+"/rule/"+sel.value,page_title:"Qualitative Analysis: "+sel.selectedOptions[0].text};gtag("event","page_view",page)};
const h=new URLSearchParams(location.hash.slice(1)).get("rule");if(rules.some(r=>r.id==h))sel.value=h;show();
</script>''')

page("webservices.html","Web Services",'''<p class="lead">The original project offered a web service that used a machine learning model to recommend method mappings between two third-party libraries.</p>
<div class="panel"><img class="photo" src="images/leon.jpg" alt="Leon Reznik"><h3>No longer running</h3><p>It was hosted on Azure Machine Learning Studio (classic), which Microsoft <a href="https://learn.microsoft.com/en-us/lifecycle/products/machine-learning-studio-classic">retired on 31 August 2024</a>. For the validated mappings as data, use <a href="data.json">data.json</a>.</p></div>
<div class="panel"><img class="photo" src="images/ali.jpg" alt="Ali Ouni"><h3>How it worked</h3><p>Alrubaye, Hussein, Mohamed Wiem Mkaouer, Igor Khokhlov, Leon Reznik, Ali Ouni and Jason Mcgoff. <a href="https://arxiv.org/abs/1906.02882">Learning to Recommend Third-Party Library Migration Opportunities at the API Level</a>. arXiv:1906.02882 (2019).</p></div>
<h2>Example request body (historical)</h2>
<pre class="panel">{"1": "-0.128588263976007", "2": "-0.104045408999844", "3": "-0.430050832298203",
 "4": "1.14199276067661", "5": "-0.768614737483865", "6": "-0.844111521518547",
 "7": "0.0815495587129935", "8": "-0.162112704746779", "output": "0"}</pre>
<h2>Example response</h2>
<pre class="panel">{"Scored Labels": "0", "Scored Probabilities": "0.0102746542543173"}</pre>''')

video=lambda i,t:f'<iframe class="video" src="https://www.youtube-nocookie.com/embed/{i}" title="{t}" allowfullscreen loading="lazy"></iframe>'
page("tools.html","Tools",f'''<div class="panel"><h3>MigrationMiner</h3><p>An automated Java tool that detects code migrations between two Java third-party libraries. Given a list of open source projects, it finds potential library migration changes, collects the code fragments where developers replaced methods of the retired library with methods of the new one, and gathers the documentation of every method involved.</p>
<p><a href="https://github.com/hussien89aa/MigrationMiner">MigrationMiner on GitHub</a></p>{video("sAlR1HNetXc","MigrationMiner demo")}</div>
<div class="panel"><h3>MigrationMapper</h3><p>The method mapping tool, with source code under the MIT license.</p><p><a href="https://github.com/smilevo/MigrationMapper">MigrationMapper on GitHub</a></p>{video("D-01g2GjuTg","MigrationMapper demo")}</div>''')

page("publications.html","Publications",'''<p class="lead">Recent papers are on <a href="https://scholar.google.com/citations?user=Qq_cPWUAAAAJ">Google Scholar</a>.</p>
<div class="panel">Alrubaye, H. and Mkaouer, M. W. (2018). <a href="https://dl.acm.org/citation.cfm?id=3291299">Automating the detection of third-party Java library migration at the function level</a>. Proceedings of the 28th Annual International Conference on Computer Science and Software Engineering, pp. 60-71.</div>
<div class="panel">Alrubaye, H., Mkaouer, M. W. and Ouni, A. (2019). <a href="https://dl.acm.org/citation.cfm?id=3339129">On the Use of Information Retrieval to Automate the Detection of Third-Party Java Library Migration at the Function Level</a>. 27th IEEE/ACM International Conference on Program Comprehension.</div>
<div class="panel">Alrubaye, H. and Mkaouer, M. W. (2019). <a href="https://books.google.com/books?id=uPSDDwAAQBAJ&amp;pg=PA295">Variability in Library Evolution</a>. Software Engineering for Variability Intensive Systems: Foundations and Applications, p. 295.</div>
<div class="panel">Alrubaye, H., Mkaouer, M. W., Khokhlov, I., Reznik, L., Ouni, A. and Mcgoff, J. (2019). <a href="https://arxiv.org/abs/1906.02882">Learning to Recommend Third-Party Library Migration Opportunities at the API Level</a>. arXiv:1906.02882.</div>''')

page("about.html","About",'''<p class="lead">Biographies updated December 2026.</p>
<h2>Main author</h2><div class="panel"><img class="photo" src="images/hussein.jpg" alt="Hussein Alrubaye"><h3>Hussein Alrubaye</h3><p>Hussein Alrubaye is a Senior Software Engineer at Microsoft and an accomplished researcher in artificial intelligence, machine learning, and software engineering. At Microsoft, his work spans operating system graphics cloud, core OS architecture, Windows security, intelligent Azure cloud edge, and applied AI research. Before joining Microsoft, he worked as a Software Engineer at Xerox and gained industry experience through engineering roles at Emerge.</p>
<p>He holds both a Ph.D. and a Master’s degree in Computer Software Engineering from the Rochester Institute of Technology (RIT). In recognition of his technical expertise and community contributions, he was named a Microsoft Most Valuable Professional (MVP) in 2017.</p>
<p><a href="https://mvp.microsoft.com/en-us/PublicProfile/5002288">Microsoft Most Valuable Professional (2017)</a></p></div>
<h2>Adviser</h2><div class="panel"><img class="photo" src="images/mohamed.jpg" alt="Mohamed Wiem Mkaouer"><h3>Mohamed Wiem Mkaouer</h3><p>Professor of Computer Science in the College of Innovation &amp; Technology at the University of Michigan-Flint, where he also serves as Graduate Director for the Master’s programs in Software Engineering and Artificial Intelligence. Prior to joining UM-Flint, he was a faculty member and Graduate Program Director in the Software Engineering department at the Rochester Institute of Technology (RIT), where he worked closely with researchers including Hussein Alrubaye.</p></div>
<h2>Collaborators</h2>
<div class="panel"><h3><a href="http://ouniali.github.io/index.html">Ali Ouni</a></h3><p>Associate Professor, Department of Software Engineering and IT, École de technologie supérieure (ETS), University of Quebec.</p></div>
<div class="panel"><h3><a href="https://www.cs.rit.edu/~lr/">Leon Reznik</a></h3><p>Professor, Department of Computer Science, Rochester Institute of Technology.</p></div>
<div class="panel"><h3><a href="https://www.cs.rit.edu/igor-khokhlov">Igor Khokhlov</a></h3><p>Ph.D. student, Department of Computer Science, Rochester Institute of Technology.</p></div>''')

idx=open(f"{out}/index.html").read()
assert '<!--NAV-->' in idx
open(f"{out}/index.html","w").write(idx.replace('<!--NAV-->',nav("index.html")))
print("analysis:",len(rules),"rules",sum(len(r["items"]) for r in rules),"rows",len(blob),"bytes")
