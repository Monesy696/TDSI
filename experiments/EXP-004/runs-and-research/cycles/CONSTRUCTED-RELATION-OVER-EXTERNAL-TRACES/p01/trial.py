import base64,gzip,hashlib,json,sqlite3,sys,tempfile,types
from pathlib import Path
P=Path(__file__).resolve().parent;ROOT=P.parents[2];G=ROOT/'W00'/'gate'
MAP={'Playlist':('playlist',['PlaylistId']),'PlaylistTrack':('entry',['PlaylistId','TrackId']),
     'Track':('track',['TrackId','AlbumId','GenreId']),'Genre':('genre',['GenreId']),
     'Album':('album',['AlbumId','ArtistId']),'Artist':('artist',['ArtistId'])}
V='7651ba378ac2fcd0dfc3c66fb101f7a7eed3ba39a612ec642b96e20702061f15'
def enc(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def sha(x):return hashlib.sha256(x).hexdigest()
def lookup(db,t):
    label,cols=MAP[t]
    return sorted([[label,cols.index(f),MAP[b][0],MAP[b][1].index(k)] for _,i,b,f,k,*_ in db.execute('PRAGMA foreign_key_list('+t+')') if i==0 and b in MAP])
def details(db,what):
    base='SELECT DISTINCT p.PlaylistId,'
    common=' FROM Playlist p JOIN PlaylistTrack r ON p.PlaylistId=r.PlaylistId JOIN Track t ON r.TrackId=t.TrackId '
    q=base+('t.GenreId'+common if what=='genre' else 'a.ArtistId'+common+' JOIN Album a ON t.AlbumId=a.AlbumId')+' ORDER BY 1,2'
    out={k:[] for k, in db.execute('SELECT PlaylistId FROM Playlist ORDER BY 1')}
    for a,b in db.execute(q):out[a].append(b)
    return list(out.values())
def run(iso,db):
    raw=gzip.decompress(base64.b64decode((ROOT/'cycles/C24-catalog-transfer/data/music.json.gz.b64').read_bytes()))
    assert sha(raw)=='3bb756f44266af9cd0dbc9d8d908f29eb84e67c75b022408bc7cb94052372187'
    facts=json.loads(raw);out={};p=iso.HERE/'state.json'
    for arm in ('typed','ordinary','no_reinvest','stale'):
        ledger=[]
        def capture(phase,legal,goal,state=None):
            res=[]
            def callback(m):
                if m['op']=='commit':res.append(m);return
                done=len([z for z in ledger if z['phase']==phase])
                assert not res and m==dict(op='describe',table=legal[done])
                y=dict(version='obsolete' if arm=='stale' and phase=='extend' else V,edges=lookup(db,m['table']))
                c=len(enc(m))+len(enc(y))+2; ledger.append(dict(phase=phase,request=m,reply=y,bytes=c))
                assert len(ledger)<=3 and sum(z['bytes'] for z in ledger)<=1024
                return y
            if state is not None:p.write_bytes(enc(state))
            iso.child(dict(phase=phase,legal=legal,goal=goal,version=V,arm=arm),callback,p if state is not None else None)
            assert len(res)==1 and len([z for z in ledger if z['phase']==phase])==len(legal)
            return res[0]['model']
        def evalp(model,goals):
            res=[];p.write_bytes(enc(dict(model=model,facts=facts)))
            iso.child(dict(phase='eval',goals=goals,arm=arm),lambda m:res.append(m),p)
            assert len(res)==1 and res[0]['op']=='values'
            return res[0]['output']
        first=capture('initial',['PlaylistTrack','Track'],'genre'); old=evalp(first,['genre'])
        assert old['genre']==details(db,'genre')
        latter=capture('extend',[] if arm=='no_reinvest' else ['Album'],'artist',first)
        final=evalp(latter,['artist','genre','unsupported'])
        out[arm]=dict(ledger=ledger,first=first,latter=latter,qualified_before_extension=True,old=old,final=final,
                      state_bytes=len(enc(latter)))
    return dict(source=V,projection_bytes=len(raw),result=out,version=sqlite3.sqlite_version)
if __name__=='__main__':
    path=Path(sys.argv[1]).resolve();assert sha(path.read_bytes())==V
    db=sqlite3.connect(path.as_uri()+'?mode=ro&immutable=1',uri=True)
    sys.path.insert(0,str(G));iso=types.ModuleType('pathgate');iso.__file__=str(G/'run.py')
    exec(compile(Path(iso.__file__).read_text(),iso.__file__,'exec'),iso.__dict__)
    with tempfile.TemporaryDirectory() as t:
        iso.HERE=Path(t);(iso.HERE/'learner.py').write_bytes((P/'worker.py').read_bytes())
        print(enc(run(iso,db)).decode())
