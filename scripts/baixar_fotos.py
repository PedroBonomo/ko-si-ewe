#!/usr/bin/env python3
"""Importa fotos candidatas licenciadas; não valida a identificação visual."""
import argparse, csv, html, io, json, re, time, unicodedata
from pathlib import Path
from urllib.parse import unquote, urlsplit
import requests
from PIL import Image, ImageOps
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

ROOT=Path(__file__).resolve().parents[1]
INAT='https://api.inaturalist.org/v1'
COMMONS='https://commons.wikimedia.org/w/api.php'
LIC={'cc0':('CC0 1.0','https://creativecommons.org/publicdomain/zero/1.0/'),
     'cc-by':('CC BY 4.0','https://creativecommons.org/licenses/by/4.0/'),
     'cc-by-sa':('CC BY-SA 4.0','https://creativecommons.org/licenses/by-sa/4.0/')}
# Sinônimos botânicos usados apenas se o nome original não retornar um táxon exato.
SYN={'Salvia rosmarinus':['Rosmarinus officinalis'], 'Dracaena trifasciata':['Sansevieria trifasciata'],
     'Dracaena angolensis':['Sansevieria cylindrica'], 'Coleus barbatus':['Plectranthus barbatus'],
     'Pleroma granulosum':['Tibouchina granulosa'], 'Monteverdia ilicifolia':['Maytenus ilicifolia'],
     'Dysphania ambrosioides':['Chenopodium ambrosioides'], 'Mimosa tenuiflora':['Mimosa hostilis']}
# O material ritual não é necessariamente a foto da planta inteira.
SPECIAL={51,52,97,158}
S=requests.Session()
S.headers.update({'User-Agent':'KoSiEweBotanicalPhotoImporter/1.0 (https://github.com/PedroBonomo/ko-si-ewe)'})
S.mount('https://',HTTPAdapter(max_retries=Retry(total=2,backoff_factor=1,status_forcelist=[429,500,502,503,504],respect_retry_after_header=True)))
Image.MAX_IMAGE_PIXELS=60_000_000

def norm(s):
    return ''.join(c for c in unicodedata.normalize('NFD',s) if unicodedata.category(c)!='Mn').lower()
def path_for(h):
    slug=re.sub('[^a-z0-9]+','-',norm(h['name'])).strip('-')
    return f"images/ervas/{h['id']:03d}-{slug}.webp"
def get_json(url,params):
    time.sleep(1.05)
    r=S.get(url,params=params,timeout=35);r.raise_for_status();d=r.json()
    if 'error' in d: raise ValueError(str(d['error']))
    return d

def strip_markup(s):
    return ' '.join(html.unescape(re.sub(r'<[^>]*>',' ',str(s))).split())
def exact_species(s):
    return bool(re.fullmatch(r'[A-Z][a-z]+ (?:×\s*)?[a-z][a-z-]+',s.strip()))

def commons_photo(source):
    u=urlsplit(source)
    if u.hostname!='commons.wikimedia.org' or not u.path.startswith('/wiki/File:'):return None
    title=unquote(u.path[len('/wiki/'):])
    d=get_json(COMMONS,{'action':'query','format':'json','titles':title,'prop':'imageinfo','iiprop':'url|extmetadata|mime|mediatype','iiurlwidth':1000,'redirects':1})
    for p in d.get('query',{}).get('pages',{}).values():
        for a in p.get('imageinfo',[]):
            if a.get('mediatype')!='BITMAP' or a.get('mime') not in ('image/jpeg','image/png','image/webp'):continue
            m=a.get('extmetadata',{});v=lambda k:strip_markup(m.get(k,{}).get('value',''))
            lic=v('LicenseShortName');url=v('LicenseUrl');author=v('Artist') or v('Attribution')
            if not author or not url:continue
            if not re.fullmatch(r'CC (?:BY|BY-SA) (?:[1-4]\.\d)(?: [A-Za-z -]+)?|CC0(?: 1\.0)?',lic,re.I):continue
            lu=urlsplit(url)
            if lu.hostname not in ('creativecommons.org','www.creativecommons.org') or not (lu.path.startswith('/licenses/by/') or lu.path.startswith('/licenses/by-sa/') or lu.path.startswith('/publicdomain/zero/')):continue
            if v('Restrictions') and v('Restrictions').lower() not in ('none','no known restrictions'):continue
            return {'url':a.get('thumburl') or a.get('url'),'source':a.get('descriptionurl') or source,'author':author,'license':lic,'licenseUrl':url,'match':'Referência Wikimedia indicada no catálogo ou na revisão; conferir visualmente.'}
    return None

def inat_candidates(scientific):
    for name in [scientific]+SYN.get(scientific,[]):
        d=get_json(INAT+'/taxa',{'q':name,'rank':'species','is_active':'true','per_page':30})
        exact=[t for t in d.get('results',[]) if norm(t.get('name','')).replace('× ','')==norm(name).replace('× ','') and t.get('rank')=='species' and t.get('is_active',True)]
        if len(exact)!=1:continue
        t=exact[0]
        obs=get_json(INAT+'/observations',{'taxon_id':t['id'],'quality_grade':'research','photos':'true','photo_license':'cc0,cc-by,cc-by-sa','per_page':30,'order_by':'votes','order':'desc'})
        for o in obs.get('results',[]):
            if (o.get('taxon') or {}).get('id')!=t['id'] or o.get('quality_grade')!='research':continue
            for p in o.get('photos',[]):
                lc=p.get('license_code');attr=p.get('attribution');url=p.get('url')
                if lc not in LIC or not attr or not url or not p.get('id'):continue
                large=re.sub(r'/square\.(jpg|jpeg|png|webp)(?=\?|$)',r'/large.\1',url,flags=re.I)
                lic,licurl=LIC[lc]
                yield {'url':large,'source':f"https://www.inaturalist.org/photos/{p['id']}",'observation':f"https://www.inaturalist.org/observations/{o['id']}",'author':attr,'license':lic,'licenseUrl':licurl,'match':f"Táxon {t['name']}; observação com grau de pesquisa. Conferir visualmente."}
        return

def save_photo(candidate,target):
    url=candidate.get('url') or ''
    u=urlsplit(url)
    allowed=('upload.wikimedia.org','inaturalist-open-data.s3.amazonaws.com','static.inaturalist.org','www.inaturalist.org','inaturalist.org')
    if u.scheme!='https' or u.hostname not in allowed:raise ValueError('Servidor de fotografia não previsto')
    with S.get(url,stream=True,timeout=45) as r:
        r.raise_for_status();buf=bytearray()
        for chunk in r.iter_content(65536):
            buf.extend(chunk)
            if len(buf)>25*1024*1024:raise ValueError('Foto acima do limite de 25 MB')
    with Image.open(io.BytesIO(buf)) as im:
        im=ImageOps.exif_transpose(im).convert('RGB')
        if min(im.size)<250:raise ValueError('Foto pequena demais')
        im.thumbnail((1000,1000),Image.Resampling.LANCZOS)
        target.parent.mkdir(parents=True,exist_ok=True)
        tmp=target.with_suffix('.tmp')
        try:im.save(tmp,format='WEBP',quality=84,method=4);tmp.replace(target)
        finally:tmp.unlink(missing_ok=True)

def write_json(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def check_ui(root):
    a=(root/'app.js').read_text(encoding='utf-8');i=(root/'index.html').read_text(encoding='utf-8')
    if 'function photoInfo(h)' not in a or 'function credit(h)' not in a or 'const imagePath=h=>' not in a or not re.search(r'<script\b[^>]*src="app\.js[^" ]*"[^>]*></script>',i):
        raise ValueError('Interface diferente da versão 2.1. Não vou modificar o site sem conferir o código.')
    return a,i

def install_ui(root,a,i):
    info="function photoInfo(h){const p=(window.CREDITOS_FOTOS||{})[imagePath(h)];return p?{url:imagePath(h),credit:p.author+' · '+p.license+' · convertida para WebP',source:p.source,licenseUrl:p.licenseUrl}:h.image?{url:h.image,credit:h.imageCredit||'Imagem cadastrada',source:h.imageSource||''}:photoDefaults[h.id]||null}"
    credit='''function credit(h){const p=photoInfo(h);return p&&p.source&&safeURL(p.source)?`<a class="credit" target="_blank" rel="noopener noreferrer" href="${safeURL(p.source)}">Foto: ${esc(p.credit)}</a>${p.licenseUrl&&safeURL(p.licenseUrl)?` <a class="credit" target="_blank" rel="noopener noreferrer" href="${safeURL(p.licenseUrl)}">Licença</a>`:''}`:''}'''
    a=re.sub(r'^function photoInfo\(h\).*$',lambda _:info,a,count=1,flags=re.M)
    a=re.sub(r'^function credit\(h\).*$',lambda _:credit,a,count=1,flags=re.M)
    if 'data/creditos-fotos.js' not in i:
        i=re.sub(r'(<script\b[^>]*src="app\.js[^" ]*"[^>]*></script>)',r'<script defer src="data/creditos-fotos.js"></script>\1',i,count=1)
    i=re.sub(r'src="app\.js(?:\?[^" ]*)?"','src="app.js?v=2.1-fotos"',i,count=1)
    (root/'app.js').write_text(a,encoding='utf-8');(root/'index.html').write_text(i,encoding='utf-8')

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--limite',type=int,default=180,help='Quantidade máxima de novas tentativas');parser.add_argument('--root',type=Path,default=ROOT);args=parser.parse_args()
    if not 1<=args.limite<=1000:parser.error('limite deve ser entre 1 e 1000')
    root=args.root.resolve();data=root/'data';cat=json.loads((data/'catalogo.json').read_text(encoding='utf-8-sig'));herbs=cat['herbs']
    a,i=check_ui(root)
    meta=data/'creditos-fotos.json';credits=json.loads(meta.read_text(encoding='utf-8')) if meta.exists() else {}
    manual={};over=data/'fotos-revisadas.csv'
    if over.exists():
        with over.open(encoding='utf-8-sig',newline='') as f:
            manual={int(r['ficha']):r for r in csv.DictReader(f,delimiter=';') if r.get('ficha')}
    rows=[];attempts=0;downloaded=0
    for h in herbs:
        ident=h['id'];path=path_for(h);target=root/path;sc=h['scientific'].strip();override=manual.get(ident,{})
        row={'ficha':ident,'erva':h['name'],'nome_cientifico':sc,'arquivo':path,'status':'','observacao':'','fonte':''}
        def mark(status,msg='',source=''):
            row.update(status=status,observacao=msg,fonte=source);rows.append(row);print(f"{ident:03d} {h['name']}: {status} {msg}",flush=True)
        if target.exists():
            mark('existente' if path in credits else 'revisar_credito','Arquivo preservado.',credits.get(path,{}).get('source',''));continue
        source=override.get('fonte_commons','').strip() or str(h.get('imageSource','')).strip()
        query=override.get('nome_cientifico_confirmado','').strip() or sc
        if not source and (not exact_species(query) or ident in SPECIAL and not override):
            mark('revisao_manual','Nome ambíguo, variedade ou parte ritual; indicar espécie confirmada ou página de fotografia no Wikimedia Commons.');continue
        if attempts>=args.limite:mark('nao_tentado','Limite da execução.');continue
        attempts+=1
        try:
            candidate=None
            if source:
                candidate=commons_photo(source)
                if candidate:
                    try:save_photo(candidate,target)
                    except (requests.RequestException,ValueError,OSError) as e:print('  Commons:',str(e)[:180]);candidate=None
            if not candidate and exact_species(query) and (ident not in SPECIAL or override):
                for p in inat_candidates(query):
                    try:save_photo(p,target);candidate=p;break
                    except (requests.RequestException,ValueError,OSError) as e:print('  Foto rejeitada:',str(e)[:160])
            if not candidate:mark('sem_foto','Nenhuma foto compatível encontrada; conferir nome e licença.');continue
            credits[path]={k:v for k,v in candidate.items() if k!='url'};credits[path].update(herb=h['name'],scientific=query,modifications='Redimensionamento e conversão para WebP, sem recorte intencional.')
            downloaded+=1;mark('baixada',candidate['match'],candidate['source'])
        except (requests.RequestException,ValueError,OSError,KeyError) as e:mark('erro',str(e)[:250])
    write_json(meta,credits)
    (data/'creditos-fotos.js').write_text('window.CREDITOS_FOTOS = '+json.dumps(credits,ensure_ascii=True)+';\n',encoding='utf-8')
    with (data/'relatorio-fotos.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['ficha','erva','nome_cientifico','arquivo','status','observacao','fonte'],delimiter=';');w.writeheader();w.writerows(rows)
    # A interface já carrega os créditos; o importador não modifica HTML ou JavaScript.
    summary=f"Novas fotos: {downloaded} / {len(herbs)} fichas. Fotos locais com créditos: {sum((root/p).exists() for p in credits)}. Confira data/relatorio-fotos.csv e revise visualmente antes de publicar."
    print(summary,flush=True)
    import os
    if os.environ.get('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'],'a',encoding='utf-8') as f:f.write('## Resultado da importação\n\n'+summary+'\n')
if __name__=='__main__':main()
