"""Load a mysqldump file into SQLite (data only, nothing is executed from the dump)."""
import re, sqlite3, sys
ESC={'n':'\n','r':'\r','t':'\t','0':'\0','Z':'\x1a','b':'\b'}
TOK=re.compile(r"\s*(?:'((?:[^'\\]|\\.|'')*)'|(NULL)|([^,()']+))\s*([,)])",re.S)
def unesc(s): return re.sub(r"\\(.)|''",lambda m:"'" if m.group(1) is None else ESC.get(m.group(1),m.group(1)),s,flags=re.S)
def rows(s):
    i=0
    while True:
        i=s.find('(',i)
        if i<0: return
        i+=1; row=[]
        while True:
            m=TOK.match(s,i)
            if not m: raise ValueError("parse error near %r"%s[i:i+80])
            q,null,raw,end=m.groups(); i=m.end()
            row.append(unesc(q) if q is not None else None if null else raw.strip())
            if end==')': break
        yield row
src,out=sys.argv[1:]
db=sqlite3.connect(out); cols={}; cur=None
for line in open(src,encoding='utf-8',errors='replace'):
    if line.startswith('CREATE TABLE `'): cur=line.split('`')[1]; cols[cur]=[]
    elif cur and line.startswith('  `'): cols[cur].append(line.split('`')[1])
    elif cur and line.startswith(')'):
        db.execute('CREATE TABLE "%s"(%s)'%(cur,','.join('"%s"'%c for c in cols[cur]))); cur=None
    elif line.startswith('INSERT INTO `'):
        t=line.split('`')[1]
        db.executemany('INSERT INTO "%s" VALUES(%s)'%(t,','.join('?'*len(cols[t]))),rows(line[line.index(' VALUES ')+8:]))
db.commit()
for t in cols: print(t, db.execute('SELECT count(*) FROM "%s"'%t).fetchone()[0], ','.join(cols[t]))
