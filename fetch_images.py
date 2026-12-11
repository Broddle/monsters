import json, pathlib, re, time, urllib.request, urllib.parse
root=pathlib.Path(__file__).parent
names=json.loads((root/'monstres.json').read_text())
folder=root/'images'; folder.mkdir(exist_ok=True)
manifest={}; sources={}; missing=[]
headers={'User-Agent':'MonsterHunterDex/1.3 (personal learning project)'}
def get(url):
    with urllib.request.urlopen(urllib.request.Request(url,headers=headers),timeout=15) as r: return r.read()
def api(base, **params):
    time.sleep(.25)
    return json.loads(get(base+'?'+urllib.parse.urlencode(dict(format='json',formatversion=2,**params))))
def norm(s): return re.sub(r'[^a-z0-9]','',s.lower())
active=[]
for base in ['https://monsterhunterwiki.org/api.php','https://monsterhunter.fandom.com/api.php']:
    try:
        if api(base,action='query',meta='siteinfo').get('query'): active.append(base)
    except Exception as e: print(base,e,flush=True)
def candidates(base,name):
    data=api(base,action='query',prop='images',titles=name,redirects=1,imlimit=500)
    files=[x['title'] for p in data.get('query',{}).get('pages',[]) for x in p.get('images',[])]
    key=norm(name)
    def valid(t):
        stem=t.rsplit('.',1)[0].split(':',1)[-1]; n=norm(stem)
        return bool(re.search(r'\b(?:render|model)\b',stem.replace('_',' ').replace('-',' '),re.I)) and bool(re.fullmatch(r'(?:mh[a-z0-9]{0,12})?'+re.escape(key)+r'(?:render|model)\d*',n))
    hits=[t for t in files if valid(t)]
    if not hits:
        data=api(base,action='query',list='search',srnamespace=6,srsearch='"'+name+'" render',srlimit=50)
        hits=[x['title'] for x in data.get('query',{}).get('search',[]) if valid(x['title'])]
    return sorted(set(hits))
for i,name in enumerate(names,1):
    for base in active:
        try:
            for title in candidates(base,name):
                d=api(base,action='query',prop='imageinfo',titles=title,iiprop='url|mime',iiurlwidth=640)
                info=d['query']['pages'][0]['imageinfo'][0]
                try: b=get(info.get('thumburl',info['url']))
                except Exception: b=get(info['url'])
                ext='png' if b.startswith(b'\x89PNG\r\n\x1a\n') else 'jpg' if b.startswith(b'\xff\xd8') else 'webp' if b[:4]==b'RIFF' and b[8:12]==b'WEBP' else None
                if not ext or len(b)<100: continue
                fn=f'mh-{i:04d}.{ext}'; (folder/fn).write_bytes(b); manifest[name]='images/'+fn; sources[name]=info['url']; break
            if name in manifest: break
        except Exception as e: print(name, str(e),flush=True)
    if name not in manifest: missing.append(name)
    print(f'{i}/{len(names)} {name}: '+('OK' if name in manifest else 'absent'),flush=True)
    (folder/'manifest.js').write_text('window.MH_IMAGES = '+json.dumps(manifest,ensure_ascii=False)+';',encoding='utf-8')
    if not active: break
(root/'sources.json').write_text(json.dumps(sources,ensure_ascii=False,indent=2),encoding='utf-8')
(root/'images_manquantes.txt').write_text('\n'.join(n for n in names if n not in manifest),encoding='utf-8')
print(f'{len(manifest)}/{len(names)} images',flush=True)
if not manifest: raise SystemExit('Aucune image récupérée : voir les logs.')
