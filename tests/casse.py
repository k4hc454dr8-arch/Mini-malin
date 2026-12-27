"""Essais de Mini's Malins. À lancer avant chaque mise à jour : python3 tests/casse.py [dossier du jeu]
Tout doit être OK, sinon on ne publie pas. Une erreur trouvée = un essai ajouté ici. Rien n'est envoyé au vrai serveur."""
import sys, os, re, json, threading, functools, http.server
from playwright.sync_api import sync_playwright
ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), '..'))
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(s, *a, **k): super().__init__(*a, directory=ROOT, **k)
    def log_message(s, *a): pass
    def do_GET(s):
        if s.path.split('?')[0] in ('/', '/index.html'): # on retire les accolades autour du script pour pouvoir l'inspecter
            h = open(ROOT + '/index.html', encoding='utf8').read().replace('<script>\n{\n', '<script>\n', 1); i = h.rindex('\n}\n</script>'); h = h[:i] + h[i+2:]
            if 'tout' not in s.path: h = re.sub(r'<div id="demar".*?</p></div></div>', '', h, count=1).replace("load('mm_3d', 1)", "load('mm_3d', 0)") # essais plus rapides sans l'écran de démarrage ni le décor 3D : ils ont leurs propres essais (demarrage, relief)
            b = h.encode()
            s.send_response(200); s.send_header('Content-Type', 'text/html; charset=utf-8'); s.send_header('Content-Length', str(len(b))); s.end_headers(); s.wfile.write(b)
        else: super().do_GET()
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start(); URL = f'http://localhost:{srv.server_port}/'
VOIX = """(()=>{class U{constructor(t){this.text=t}}window.SpeechSynthesisUtterance=U;const q=[];let busy=false;const s={speaking:false,tok:0,getVoices:()=>[{name:'Audrey',lang:'fr-FR',voiceURI:'a'},{name:'Samantha',lang:'en-US',voiceURI:'b'}],cancel(){q.length=0;busy=false;s.speaking=false;s.tok++},speak(u){q.push(u);run()}};
function run(){if(busy||!q.length)return;busy=true;s.speaking=true;const u=q.shift(),k=s.tok;setTimeout(()=>{if(k!==s.tok)return;u.onstart&&u.onstart({});setTimeout(()=>{if(k!==s.tok)return;busy=false;s.speaking=false;u.onend&&u.onend({});run()},5)},1)}Object.defineProperty(window,'speechSynthesis',{value:s})})()"""
R = []
def ok(nom, v, info=''): R.append(bool(v)); print('OK   ' if v else 'CASSE', nom, '' if v else info, flush=True)
def essai(f):
    try: f()
    except Exception as x: ok(f.__name__, False, str(x)[:300])
    for c in B.contexts: c.close()
with sync_playwright() as p:
    B = p.webkit.launch() if os.environ.get('SAFARI') else p.chromium.launch(executable_path=os.environ.get('CHROME', '/usr/bin/google-chrome'), args=['--no-sandbox'])
    def new(kids=[], store={}, ua=None, vp=(390, 844)):
        c = B.new_context(viewport={'width': vp[0], 'height': vp[1]}, has_touch=True, service_workers='block', **({'user_agent': ua} if ua else {})); c.route('**/*workers.dev/**', lambda r: r.abort())
        g = c.new_page(); g.errs = []; g.on('pageerror', lambda e: g.errs.append(str(e))); g.add_init_script(VOIX); g.goto(URL)
        g.evaluate("([k,s])=>{localStorage.clear();if(!('mm_son' in s))localStorage.setItem('mm_son','1');if(k.length)localStorage.setItem('mm_kids',JSON.stringify(k));for(const f in s)localStorage.setItem(f,JSON.stringify(s[f]))}", [kids, store]); g.reload(); g.wait_for_timeout(250); return g
    scr = "document.querySelector('.screen.on').id"; noms = "kids.map(k=>k.name+':'+k.stars).sort().join(' ')"
    DB = {}
    def serveur(g): # même logique que les fonctions du vrai serveur
        def f(fn, b):
            if fn == 'creer': DB['ABCDEFGHJKMN'] = {'rev': 1, 'data': b['p_data']}; return {'code': 'ABCDEFGHJKMN', 'rev': 1}
            d = DB.get(b['p_code'])
            if not d: return {'erreur': 'inconnu'}
            if fn == 'supprimer': DB.clear(); return {'ok': True}
            if d['rev'] != b['p_rev']: return {'rev': d['rev'], 'data': d['data'], 'conflit': fn == 'ecrire'}
            if fn == 'ecrire': d['data'] = b['p_data']; d['rev'] += 1
            return {'rev': d['rev']}
        g.expose_function('pysrv', f); g.evaluate("()=>{srv=(f,b)=>pysrv(f,JSON.parse(JSON.stringify(b)))}")
    def creer(g): DB.clear(); serveur(g); g.evaluate("famCreate()"); g.wait_for_timeout(1200)
    def joindre(g): serveur(g); g.evaluate("async()=>{$('#famIn').value='ABCDEFGHJKMN';await famJoin()}"); g.wait_for_timeout(700)
    def sync(*gs):
        for g in gs: g.evaluate("famSync()"); g.wait_for_timeout(350)

    def questions():
        g = new([{'name': 'Adam'}]); r = g.evaluate("""()=>{useKid(0);const bad=new Set();let ecrit=0,avion=0;for(const G in GAMES)for(let l=0;l<5;l++)for(let i=0;i<3000;i++){const q=GAMES[G].gen[l](),h=q.opts.map(o=>String(o.html)),k=G+(l+1)+' '+q.key;
          if(q.opts.filter(o=>o.ok).length!==1||new Set(h).size!==h.length||q.opts.length<3||/undefined|NaN/.test(JSON.stringify([q.q,q.say,q.help,q.explain])))bad.add(k);
          const t=String(q.opts.find(o=>o.ok).html).replace(/<[^>]*>/g,'').trim();if((G==='lettres'||G==='chiffres')&&/^[\\p{L}\\d]+$/u.test(t)&&(q.q.match(/[\\p{L}\\d]+/gu)||[]).includes(t)&&!/[+−]|après/.test(q.q))ecrit++;
          if(q.key.startsWith('ivole')&&h.includes('✈️')&&!q.opts.find(o=>o.ok).html.includes('✈️'))avion++}return [[...bad],ecrit,avion]}""")
        ok('questions : une seule bonne réponse, pas de doublon', not r[0], r[0][:5]); ok('la réponse n\'est pas écrite dans la question', r[1] == 0, r[1]); ok('intrus : jamais l\'avion avec des oiseaux', r[2] == 0, r[2])
    def reprise():
        g = new([{'name': 'Adam', 'stars': 50}, {'name': 'Lina', 'stars': 80}]); s = g.evaluate("JSON.parse(JSON.stringify(kids))")
        g.evaluate("()=>{parentOpen=true;openProfile(1);$('#pDel').click();$('#pDel').click()}"); g.evaluate("s=>{toLoad=s.map(cleanKid);$('#loadOk').click()}", s)
        creer(g); g2 = new(); joindre(g2); g2.evaluate("()=>{useKid(0);stars+=2;saveKids()}"); sync(g2, g); a, b = g.evaluate(noms), g2.evaluate(noms); ok('enfant supprimé puis repris : reste sur les 2 téléphones', a == b and 'Lina' in a, [a, b])
        g.evaluate("()=>{parentOpen=true;openProfile(kids.findIndex(k=>k.name==='Lina'));$('#pDel').click();$('#pDel').click()}"); sync(g, g2); ok('enfant supprimé : disparaît bien des 2 téléphones', 'Lina' not in g.evaluate(noms) + g2.evaluate(noms))
        g.evaluate("s=>{toLoad=s.map(cleanKid);$('#loadOk').click()}", s); g.wait_for_timeout(300); sync(g, g2); a, b = g.evaluate(noms), g2.evaluate(noms); ok('repris avec un code famille actif', 'Lina' in a and 'Lina' in b and a.count('Adam') == 1, [a, b])
        k = [{'name': 'Lina', 'id': 'abcdefgh12', 'stars': 5}]; g = new(k, {'mm_gone': ['abcdefgh12']}); creer(g); g2 = new(); joindre(g2); ok('enfant déjà repris avec l\'ancienne version : protégé', 'Lina' in g2.evaluate(noms), g2.evaluate(noms))
    def verrou():
        g = new([{'name': 'Adam'}, {'name': 'Lina'}]); g.click('#kidEdit')
        for i in range(3): g.fill('#gateIn', '1'); g.click('#gateOk')
        g.reload(); g.wait_for_timeout(250); g.click('#kidEdit'); g.evaluate("$('#gateIn').value=gateAns"); g.click('#gateOk'); ok('verrou : recharger n\'annule pas l\'attente', not g.evaluate('parentOpen'))
        g = new([{'name': 'Adam'}, {'name': 'Lina'}]); g.click('#kidEdit'); g.evaluate("$('#gateIn').value=gateAns"); g.click('#gateOk'); ok('verrou : le bon calcul ouvre', g.evaluate('editing')); g.click('#kidEdit'); g.click('#kidSuivi'); g.wait_for_timeout(150)
        ok('verrou : refermé après « Terminé »', g.evaluate("$('#gate').classList.contains('on')") and g.evaluate(scr) == 'kids')
    def textes():
        g = new([{'name': 'Adam'}]); g.evaluate("()=>{useKid(0);goHome()}"); a = g.inner_text('.parent'); creer(g); g.evaluate("goHome()"); b = g.inner_text('.parent'); ok('texte parents : vrai sans et avec code famille', "rien n'est envoyé" in a and "rien n'est envoyé" not in b and 'internet' in b, [a, b])
        ip = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 Version/18.0 Mobile/15E148 Safari/604.1'
        for ua, v in ((ip, True), (None, False)): g = new([{'name': 'Adam'}], ua=ua); g.evaluate("()=>{parentOpen=true;openSuivi(0,'kids')}"); ok('alerte 7 jours : ' + ('iPhone Safari' if v else 'pas ailleurs'), ('7 jours sans jouer' in g.inner_text('#sBody')) == v)
    def limite():
        for n, a in (('puzzle', "openWS('puzzle',2)"), ('dessin', "openWS('tracer',0)"), ('jeu bonus', "startArc(ARC[1])"), ('histoire', "STORIES[0].play()")):
            g = new([{'name': 'Adam', 'lim': 10}]); g.evaluate("()=>{useKid(0);guided=true;" + a + "}"); g.wait_for_function("$('#wsBody').children.length||arcG||!$('#ws').classList.contains('on')"); g.wait_for_timeout(300); g.evaluate("dayLog().t=795"); g.wait_for_timeout(5400); x = g.evaluate('ended'); g.evaluate("dayLog().t=901"); g.wait_for_timeout(5400); ok(f'limite : {n} pas coupé tout de suite, mais fini après 5 min', not x and g.evaluate('ended'), x)
        g = new([{'name': 'Adam', 'lim': 10}]); g.evaluate("()=>{useKid(0);guided=true;openWS('puzzle',0);dayLog().t=650;startPuz()}"); g.wait_for_timeout(200); ok('limite : pas de nouvelle partie après', g.evaluate('ended'))
    def etoiles():
        g = new([{'name': 'Adam', 'stars': 100}]); creer(g); g2 = new(); joindre(g2); sync(g2, g)
        for x, o in ((g, '🏆'), (g2, '🐉')): x.evaluate("o=>{useKid(0);stars-=100;prof.owned.push(o);saveKids();clearTimeout(famT)}", o)
        sync(g, g2); g2.evaluate("()=>{stars+=10;saveKids()}"); sync(g2, g, g2); ok('étoiles gagnées après un double achat : gardées', g.evaluate(noms) == g2.evaluate(noms) == 'Adam:10', [g.evaluate(noms), g2.evaluate(noms)])
        g.evaluate("()=>{useKid(0);stars+=4;saveKids();clearTimeout(famT)}"); g2.evaluate("()=>{useKid(0);stars+=6;saveKids();clearTimeout(famT)}"); sync(g, g2, g); ok('étoiles des 2 téléphones additionnées', g.evaluate(noms) == g2.evaluate(noms) == 'Adam:20', [g.evaluate(noms), g2.evaluate(noms)])
    def homonymes():
        for b, att in (('#famDiff', 'Adam:10 Adam:30'), ('#famSame', 'Adam:40')):
            g = new([{'name': 'Adam', 'stars': 10}]); creer(g); g2 = new([{'name': 'Adam', 'stars': 30}]); g2.evaluate("()=>{parentOpen=true;openFam('settings')}"); joindre(g2); q = g2.is_visible('#famTwin'); g2.click(b, timeout=15000); g2.wait_for_timeout(700); sync(g2, g); ok(f'même prénom : on demande ({b})', q and g.evaluate(noms) == g2.evaluate(noms) == att, [g.evaluate(noms), g2.evaluate(noms)])
    def seul():
        g = new([{'name': 'Adam'}]); g.evaluate("()=>{parentOpen=true;openProfile(0);$('#pMore').open=true}"); g.click('#pDel', timeout=15000); g.click('#pDel'); g.wait_for_timeout(300); a = g.evaluate("[kids.length," + scr + "]"); g.reload(); g.wait_for_timeout(250); b = g.evaluate('kids.length'); g.fill('#pname', 'Zoé'); g.click('#psave'); g.wait_for_timeout(300); ok('le seul enfant peut être supprimé, puis un autre inscrit', a == [0, 'profile'] and b == 0 and g.evaluate(noms) == 'Zoé:0' and not g.errs, [a, b, g.errs])
    def horsligne():
        c = B.new_context(); c.route('**/*workers.dev/**', lambda r: r.abort()); g = c.new_page(); g.goto(URL); g.evaluate("navigator.serviceWorker.register('sw.js').then(()=>navigator.serviceWorker.ready)"); g.wait_for_timeout(2500); g.reload(); g.goto(URL + 'icon.png'); g.wait_for_timeout(600); c.set_offline(True); g.goto(URL); g.wait_for_timeout(400); ok('hors ligne : le jeu s\'ouvre, même après une image', g.evaluate("!!document.querySelector('#profile')"))
        v = [re.search(r"VERSION = '([^']+)'", open(f'{ROOT}/{f}', encoding='utf8').read()).group(1) for f in ('index.html', 'sw.js')]; ok('même version dans les 2 fichiers', v[0] == v[1], v)
        l = re.findall(r'"((?:img|fonts)/[^"]+)"', open(ROOT + '/sw.js', encoding='utf8').read()); ok('toutes les images existent', all(os.path.exists(f'{ROOT}/{x}') for x in l) and len(l) > 150)
    def niveau():
        g = new([{'name': 'Adam', 'tuto': True}]); g.evaluate("()=>{useKid(0);guided=true;gameId='chiffres';startLevel(2)}")
        for i in range(5): g.wait_for_function("!locked", timeout=20000); g.evaluate("document.querySelector('[data-ok]').click()")
        g.wait_for_selector('#stage.on', timeout=20000); ok('un niveau entier : 10 étoiles, niveau gardé', g.evaluate("JSON.parse(localStorage.mm_kids)[0]").get('stars') == 10 and not g.errs)
        g = new([{'name': 'Adam', 'tuto': True}]); g.evaluate("()=>{useKid(0);gameId='lettres';startLevel(1)}"); g.wait_for_function("!locked", timeout=20000); g.evaluate("document.querySelector('.choice:not([data-ok])').click()"); ok('confusions de lettres toujours vues par les parents', g.evaluate("Object.keys(prof.conf).length") == 1)
    def hasard():
        for vp in ((320, 568), (390, 844)):
            g = new([{'name': 'Adam', 'stars': 200, 'lim': 60}, {'name': 'Lina'}], vp=vp); g.evaluate("""async()=>{history.back=()=>{};/* le bouton retour sur « Qui joue ? » quitte le jeu : normal, mais le robot doit rester */const w=ms=>new Promise(r=>setTimeout(r,ms));for(let i=0;i<2500;i++){const a=[...document.querySelectorAll('button')].filter(b=>b.offsetParent&&!['loadFile','saveFile','installBtn','famNew'].includes(b.id));if($('#gate').classList.contains('on')&&Math.random()<.5)$('#gateIn').value=gateAns;if($('#pname').offsetParent&&!$('#pname').value)$('#pname').value='Tom';tapT=0;const b=a[Math.floor(Math.random()*a.length)];if(b)b.click();if(Math.random()<.05)dispatchEvent(new PopStateEvent('popstate'));await w(6)}}"""); ok(f'2500 touches au hasard, écran {vp[0]}', not g.errs, set(g.errs))
    def abime():
        for v in ('x', -3, 99, {}): g = new([{'name': 'Adam'}], {'mm_cur': v}); ok(f'réglage « dernier enfant » abîmé ({v})', not g.errs and g.evaluate(scr) == 'kids', g.errs)
    def fenetres():
        c = B.new_context(service_workers='block'); c.route('**/*workers.dev/**', lambda r: r.abort()); a = c.new_page(); a.add_init_script(VOIX); a.goto(URL); a.evaluate("localStorage.setItem('mm_kids',JSON.stringify([{name:'Adam',stars:10}]))"); a.reload(); a.wait_for_timeout(200)
        b = c.new_page(); b.add_init_script(VOIX); b.goto(URL); b.evaluate("()=>{useKid(0);stars+=50;prof.prog.lettres={open:4,best:{1:5,2:5,3:5},v3:1};saveKids()}"); a.wait_for_timeout(300)
        a.evaluate("()=>{useKid(0);stars+=2;saveKids()}"); b.wait_for_timeout(300); b.evaluate("()=>{useKid(0);stars+=3;saveKids()}"); a.wait_for_timeout(300)
        v = [x.evaluate("[kids[0].stars,(kids[0].prog.lettres||{}).open]") for x in (a, b)]; ok('jeu ouvert dans 2 fenêtres : rien d\'effacé', v == [[65, 4], [65, 4]], v)
        a.evaluate("()=>{window.addEventListener('storage',e=>e.stopImmediatePropagation(),true);localStorage.setItem('mm_kids',localStorage.mm_kids.replace('\"stars\":65','\"stars\":90'));document.dispatchEvent(new Event('visibilitychange'))}"); ok('fenêtre endormie qui revient : reprend les derniers progrès', a.evaluate('stars') == 90, a.evaluate('stars'))
    def muet():
        g = new([{'name': 'Adam', 'tuto': True}]); g.add_init_script("(()=>{class U{constructor(t){this.text=t}}window.SpeechSynthesisUtterance=U;Object.defineProperty(window,'speechSynthesis',{value:{speaking:false,getVoices:()=>[],cancel(){},speak(){}}})})()"); g.reload(); g.wait_for_timeout(250)
        g.evaluate("()=>{voiceBad=true;useKid(0);guided=true;gameId='lettres';startLevel(1)}"); g.wait_for_function('!locked', timeout=30000); g.evaluate("document.querySelector('.choice:not([data-ok])').click()"); g.wait_for_timeout(200); t = g.inner_text('#q'); ok('sans voix : la question reste écrite, même après une erreur', t.startswith('Où est la lettre ' + g.evaluate('cur.key')), t)
    def victoire():
        for vp in ((320, 568), (375, 667), (844, 390), (667, 375)):
            g = new([{'name': 'Maximilien-Al'}], vp=vp); g.evaluate("()=>{useKid(0);guided=true;gameId='lettres';level=1;good=5;won={pass:true,game:ARC[0]};celebrate(ARC[0])}"); g.wait_for_timeout(1600); r = g.evaluate("(()=>{const b=$('#sNext').getBoundingClientRect();return [b.top,b.bottom,innerHeight,document.elementFromPoint(b.left+b.width/2,b.top+b.height/2).id]})()"); ok(f'victoire, écran {vp[0]}x{vp[1]} : bouton visible', r[0] >= 0 and r[1] <= r[2] and r[3] == 'sNext', r)
    def lourd():
        g = new([{'name': 'Enfant0', 'stars': 7}]); r = g.evaluate("""()=>{const w='é'.repeat(20),D={t:900,q:99,ok:80,er:9,fx:9,g:Object.fromEntries(GAME_IDS.map(x=>[x,[99,88]])),a:{h:9,d:9,j:9,m:9,w:9,a:9}},J=x=>JSON.parse(JSON.stringify(x)),out=[];
          for(const n of [3,8,12]){kids=Array.from({length:n},(_,i)=>{const k={name:'Enfant'+i,stars:7,owned:SHOP.map(x=>x[0]),days:{},hard:{},conf:{},log:[],stats:{},redo:{},prog:{}};for(let d=0;d<62;d++){k.days[dayBack(d)]={};for(const t of ['aaaaaaaa1','bbbbbbbb1','cccccccc1','dddddddd1'])k.days[dayBack(d)][t]=D}
            for(let j=0;j<60;j++){k.hard['lettres|'+w+w+j]=[9,1,1.7e12+j];if(j<40)k.conf['lettres|'+w+j+'|'+w]=[9,1.7e12];k.log.push([dayBack(j),GAME_IDS[j%6],1+j%5])}for(const g of GAME_IDS){k.stats[g]={n:999,ok:900,done:9,last:1.7e12,miss:Object.fromEntries(Array.from({length:40},(_,j)=>[w+j,9]))};k.prog[g]={open:5,best:{1:5,2:5,3:5,4:5,5:5},v3:1};for(let l=1;l<6;l++)k.redo[g+l]=Array.from({length:12},(_,j)=>w+j)}return cleanKid(k)});
            const o=famData();out.push([n,weight(o),o.kids.length===n&&o.kids.every(k=>k.stars===7&&k.owned.length===15&&k.prog.heure.open===5)])}return out}"""); ok('famille de 12, quatre téléphones, 2 mois : envoi accepté', all(x[1] < 120000 and x[2] for x in r), r); print('      ', r)
    def tracer():
        g=new([{'name':'Adam'}]); r=g.evaluate("""async()=>{const w=ms=>new Promise(r=>setTimeout(r,ms));useKid(0);guided=false;const out=[];
          for(let s=0;s<3;s++)for(const ch of TR_SETS[s]){const keep=TR_SETS[s];openWS('tracer',s);await w(30);TR_SETS[s]=[ch];trCh='';startTrace();await w(60);TR_SETS[s]=keep;const W=trCv.width,H=trCv.height,m=trMask.getImageData(0,0,W,H).data,wd=trWide.getImageData(0,0,W,H).data,rr=H*.0325,R=trCv.getBoundingClientRect();
            const inW=(x,y)=>x>=0&&y>=0&&x<W&&y<H&&wd[(Math.round(y)*W+Math.round(x))*4+3]>100;let n=0;
            let edge=false;for(let x=0;x<W;x++)if(m[x*4+3]>100||m[((H-1)*W+x)*4+3]>100)edge=true;for(let y=0;y<H;y++)if(m[y*W*4+3]>100||m[(y*W+W-1)*4+3]>100)edge=true;
            const ctxs=[[trThick,H*.17,'#000'],[trThin,H*.065,'#ff6b9d']];for(let y=2;y<H;y+=5)for(let x=2;x<W;x+=5){if(m[(y*W+x)*4+3]<=100)continue;let k=true;for(let a=0;a<8;a++)if(m[(Math.round(y+Math.sin(a*.785)*rr)*W+Math.round(x+Math.cos(a*.785)*rr))*4+3]<=100)k=false;if(!k)continue;n++;for(const [c,l,col] of ctxs){c.fillStyle=col;c.beginPath();c.arc(x,y,l/2,0,7);c.fill()}}
            const s0=stars;$('#trDone').click();out.push([s,ch,stars>s0,edge,n]);hush();stopTimers()}return out}"""); bad=[x for x in r if not x[2] or x[3]]; ok(f'tracer : les {len(r)} lettres et chiffres sont faisables et entiers',not bad,bad)
    def atteignable():
        bad=[]
        for vp in ((844,390),(667,375),(568,320),(320,568),(768,1024),(1024,768)):
            g=new([{'name':'Maximilien-Al','stars':99,'tuto':True}]+[{'name':'E%d'%i} for i in range(11)],vp=vp)
            for n,a in (('kids','openKids()'),('guide',"guided=true;guideMenu('x')"),('guide4',"guided=true;guideMenu('x','Tu veux faire quoi maintenant ?')"),('home',"guided=false;goHome()"),('jeu3',"gameId='chiffres';startLevel(3)"),('jeu5m',"gameId='monde';startLevel(5)"),('ang5',"gameId='anglais';startLevel(5)"),('heure5',"gameId='heure';startLevel(5)"),('map',"openMap('lettres')"),('boutique','openShop()'),('suivi',"parentOpen=true;openSuivi(0,'kids')"),('reglages',"parentOpen=true;$('#openSettings').click()"),('profil',"parentOpen=true;openProfile(0)"),('famille',"openFam('settings')"),('protege',"parentOpen=true;show('protege')"),('accord',"openAccord(()=>{},()=>{})"),('confid',"show('confid')"),('ecoute',"soundTest(()=>{})"),('monteleson',"soundHelp(()=>{})"),('histoire','STORIES[2].play()'),('fin',"gameId='lettres';level=1;good=2;won={pass:false};finishLevel()"),('cartes',"openWS('memoire',2)"),('puzzle',"openWS('puzzle',2)"),('tracer',"openWS('tracer',0)"),('bonus','openArcMenu()'),('serpent','startArc(ARC[0])'),('foot','startArc(ARC[2])'),('temps','timeUp()'),('verrou',"openKids();parentOpen=false;parentGate(()=>{})")):
                g.evaluate("()=>{$('#gate').classList.remove('on');useKid(0);"+a+"}")
                if n.startswith(('jeu','ang','heure')): g.evaluate("next()")
                g.wait_for_timeout(420)
                r=g.evaluate("""n=>{const root=n==='verrou'?$('#gate'):document.querySelector('.screen.on');const out=[];for(const b of root.querySelectorAll('button,canvas,input:not([hidden])')){if(!b.offsetParent&&getComputedStyle(b).position!=='fixed')continue;const d=b.closest('details');if(d&&!d.open)continue;if(getComputedStyle(b).visibility==='hidden')continue;b.scrollIntoView({block:'center',inline:'center'});const r=b.getBoundingClientRect(),y=r.top+r.height/2,x=r.left+r.width/2;const e=document.elementFromPoint(x,y);if(r.width<8||y<0||y>innerHeight||x<0||x>innerWidth||!e||!(b===e||b.contains(e)||e.contains(b)))out.push((b.id||b.className||b.textContent).slice(0,20)+(e?' sous '+(e.id||e.className):' dehors'));if(b.id==='arcCv'&&(r.top<-1||r.bottom>innerHeight+1))out.push('toile coupee '+Math.round(r.top)+'-'+Math.round(r.bottom))}return out.slice(0,4)}""",n)
                if r: bad.append((vp,n,r))
            if g.errs: bad.append((vp,g.errs))
        ok('chaque bouton atteignable, 29 ecrans x 6 tailles',not bad,bad)
    def fond():
        g=new([{'name':'Adam','tuto':True}]); g.evaluate("""()=>{window.HID=false;Object.defineProperty(document,'hidden',{get:()=>HID,configurable:true});window.dit=[];const o=speechSynthesis.speak;speechSynthesis.speak=u=>{dit.push([HID,u.text]);o(u)};window.coupe=0;const c=speechSynthesis.cancel;speechSynthesis.cancel=()=>{coupe++;c()};useKid(0);guided=true;gameId='lettres';startLevel(1);dit.length=0;coupe=0;HID=true;document.dispatchEvent(new Event('visibilitychange'))}"""); g.wait_for_timeout(3500); r=g.evaluate("[coupe,dit.filter(x=>x[0]).length]"); ok('jeu en arriere-plan : le hibou se tait',r[0]>=1 and r[1]==0,r)
        g.evaluate("()=>{dit.length=0;HID=false;document.dispatchEvent(new Event('visibilitychange'))}"); g.wait_for_timeout(7000); ok('retour : la question est redite',any('lettre' in x[1] for x in g.evaluate('dit')),g.evaluate('dit'))
        g=new([{'name':'Adam'}],{'mm_voice':{'rate':'x','pitch':None,'fr':5}}); g.evaluate("()=>{const u=utter('a','fr');window.V=[u.rate,u.pitch]}"); ok('reglage de voix abime',g.evaluate("V.every(x=>typeof x==='number'&&isFinite(x))"),g.evaluate('V'))
    def images():
        g = new([{'name': 'Adam'}]); r = g.evaluate("""async()=>{const t=[...Object.values(LETTERS).map(x=>x[1]),...WORDS.map(x=>x[1]),...ANIMALS.map(x=>x[1]),...CRIES.map(x=>x[2]),...Object.keys(NAMES),...EN_ANIMALS.map(x=>x[2]),...EN_THINGS.map(x=>x[2]),...COLOR_THINGS.map(x=>x[1]),...DAY_ACTS.map(x=>x[1]),...MOVES.map(x=>x[0]),...MISSIONS.map(x=>x[0]),...RIDDLES.flatMap(x=>[x[1],...x[3]]),...SHOP.map(x=>x[0]),...PETS.map(x=>x[0]),...AVATARS.map(x=>x[0])],bad=[];for(const e of new Set(t)){const m=e.match(EMO);if(!m||m[0]!==e){bad.push(e);continue}const x=await fetch(IMG+cp(e)+'.webp');if(!x.ok)bad.push(e)}return bad}"""); ok('chaque mot a sa vraie image', not r, r)
    def dette():
        P = []; g = new([{'name': 'Adam', 'stars': 20}]); creer(g); P.append(g)
        for _ in range(2): x = new(); joindre(x); P.append(x)
        sync(*P, *P)
        for x in P: x.evaluate("()=>{clearTimeout(famT);useKid(0);stars-=20;prof.owned.push('🧢');saveKids();clearTimeout(famT)}")
        for _ in range(3): sync(*P)
        for x in P: x.evaluate("()=>{useKid(0);stars+=2;saveKids();clearTimeout(famT)}")
        for _ in range(3): sync(*P)
        v = [x.evaluate("kids[0].stars") for x in P]; ok('3 téléphones dépensent les mêmes étoiles : ni perte ni cadeau', v == [6, 6, 6], v)
    def suivi():
        g=new([{'name':'Adam','tuto':True}]); g.evaluate("()=>{useKid(0);guided=false;gameId='chiffres';startLevel(1)}"); 
        for i in range(5):
            g.wait_for_function('!locked',timeout=20000)
            if i in(1,3): g.evaluate("document.querySelector('.choice:not([data-ok])').click()")
            g.evaluate("document.querySelector('[data-ok]').click()")
        g.wait_for_timeout(300); r=g.evaluate("(()=>{const c=agg(prof,0,6);return [c.q,c.ok,c.er,c.fx,c.pct,c.lv,good,stars,P('chiffres').open,prof.now]})()"); ok('suivi exact : 5 questions, 3 du premier coup, 2 ratees puis corrigees, niveau non passe',r[:9]==[5,3,2,2,60,0,3,6,1],r)
    def milieu():
        g=new([{'name':'Adam','tuto':True,'stars':10}]); creer(g); g2=new(); joindre(g2); sync(g2,g); g.evaluate("()=>{useKid(0);guided=true;gameId='lettres';startLevel(1)}"); g.wait_for_function('!locked',timeout=20000); q=g.evaluate('cur.key')
        g2.evaluate("()=>{useKid(0);stars+=30;prof.prog.monde={open:3,best:{1:5,2:5},v3:1};saveKids()}"); sync(g2,g); a=g.evaluate("[cur.key,"+scr+",stars]"); g.evaluate("document.querySelector('[data-ok]').click()"); g.wait_for_timeout(200); b=g.evaluate("[stars,good,qi,P('monde').open]"); ok('synchro en pleine question : la partie continue, tout s additionne',a==[q,'game',40] and b==[42,1,1,3],[a,b])
        g2.evaluate("()=>{parentOpen=true;openProfile(0);$('#pDel').click();$('#pDel').click()}"); sync(g2); sync(g); g.wait_for_timeout(500); ok('enfant supprime ailleurs pendant qu il joue : pas de plantage',not g.errs and g.evaluate(scr) in('profile','kids'),[g.errs,g.evaluate(scr)]); g.wait_for_timeout(12000); ok('  et toujours rien apres 12 s',not g.errs and not g2.errs,g.errs)
    def coupure():
        g=new([{'name':'Adam','tuto':True}]); g.evaluate("()=>{useKid(0);guided=true;gameId='lettres';startLevel(1)}")
        for i in range(3): g.wait_for_function('!locked',timeout=20000); g.evaluate("document.querySelector('[data-ok]').click()")
        g.reload(); g.wait_for_timeout(300); g.click('.face-b'); g.wait_for_timeout(300); t=g.inner_text('#gCards'); g.click('.gcard >> nth=0'); g.wait_for_function('!locked',timeout=20000); ok('telephone eteint en pleine partie : reprend a la question 4','Continuer' in t and g.evaluate("[qi,good,stars]")==[3,3,6],[t,g.evaluate("[qi,good,stars]")])
        for i in range(2): g.wait_for_function('!locked',timeout=20000); g.evaluate("document.querySelector('[data-ok]').click()")
        g.reload(); g.wait_for_timeout(300); ok('eteint juste apres la derniere reponse : niveau garde',g.evaluate("[kids[0].stars,kids[0].prog.lettres.open]")==[10,2])
    def fichier():
        g=new([{'name':'Adam','stars':33,'owned':['👑'],'lim':20},{'name':'Zoé','stars':5}]); 
        g.evaluate("()=>{parentOpen=true;useKid(0);$('#openSettings').click();navigator.canShare=undefined}")
        with g.expect_download() as d: g.evaluate("$('#saveFile').click()")
        p2=d.value.path(); g2=new([{'name':'Autre'}]); g2.evaluate("()=>{parentOpen=true;useKid(0);$('#openSettings').click()}"); g2.set_input_files('#filePick',p2); g2.wait_for_timeout(300); 
        g2.evaluate("$('#loadOk').click()"); ok('vrai fichier de sauvegarde : aller-retour complet',g2.evaluate("[kids.map(k=>k.name+k.stars).join(),kids[0].owned[0],kids[0].lim]")==['Adam33,Zoé5','👑',20])
    def langue():
        g = new([{'name': 'Adam'}]); r = g.evaluate("""()=>{useKid(0);const bad=new Set(),re=/ (que|de|le|la|du) (un|une|orange|avion|eau|île|ours|oiseau|étoile|éléphant|abeille|aigle)( |\\.|,|\\?|!|$)/i;for(const G in GAMES)for(let l=0;l<5;l++)for(let i=0;i<1500;i++){const q=GAMES[G].gen[l]();for(const v of [q.say,q.explain,q.help]){const p=asParts(v).filter(x=>x[1]==='fr').map(x=>x[0]).join(' '),e=written(asParts(v));if(/Ils sont des| devient (vert|gris|violet)|que un| de o| de é/.test(p))bad.add(p);if(G==='lettres'&&v!==q.explain&&/ (bé|cé|dé|èf|jé|èl|èm|ène|pé|èr|èss|té|vé|pot|seau|riz|dit|zèd|ku)( |\\.|,|$)/.test(e))bad.add(e)}}return [...bad].slice(0,8)}"""); ok('phrases justes, et lettres écrites comme elles s\'écrivent', not r, r)
    def retour():
        g=new([{'name':'Adam','tuto':True}]); bad=[]
        for n,a in (('jeu',"gameId='lettres';startLevel(1)"),('histoire','STORIES[0].play()'),('cartes',"openWS('memoire',0)"),('serpent','startArc(ARC[0])'),('boutique','openShop()'),('suivi',"parentOpen=true;openSuivi(0,'guide')"),('reglages',"parentOpen=true;$('#openSettings').click()"),('profil',"parentOpen=true;openProfile(0)")):
            g.evaluate("()=>{useKid(0);guided=true;guideMenu('x');"+a+"}"); g.wait_for_timeout(150); k=0
            while g.evaluate(scr)!='kids' and k<8: g.evaluate("()=>{tapT=0;dispatchEvent(new PopStateEvent('popstate'))}"); g.wait_for_timeout(60); k+=1
            if k>=8 or g.errs: bad.append((n,k,g.evaluate(scr),g.errs))
        ok('bouton retour du telephone : on sort toujours, de partout',not bad,bad)
    def longue_vie():
        g=new([{'name':'Adam','tuto':True}]); r=g.evaluate("""()=>{useKid(0);const D=Date;let o=0;window.Date=class extends D{constructor(...a){a.length?super(...a):super(D.now()+o)}static now(){return D.now()+o}};for(let d=0;d<400;d++){o+=864e5;for(const G in GAMES){gameId=G;level=1+d%5;for(let i=0;i<6;i++){cur=GAMES[G].gen[level-1]();const k=Math.random()<.6;record(G,cur.label||cur.q,k);logAnswer(G,cur.label||cur.q,k,!k);if(!k)logWrong(G,cur.opts,cur.opts.find(x=>!x.ok),true);noteRedo(cur.key,k)}}stars+=20;prof.tips++;prof.xp++;saveKids()}const c=cleanKid(JSON.parse(localStorage.mm_kids)[0]);drawSuivi();return [localStorage.mm_kids.length,c.stars,Object.keys(c.days).length,petHTML().length>5,weight(famData())<120000]}"""); ok('400 jours de jeu : memoire stable, rien de perdu',r[0]<120000 and r[1]==8000 and r[2]==62 and r[3] and r[4] and not g.errs,[r,g.errs])
    def sansvoix_complet():
        g=new([{'name':'Adam','tuto':True}]); r=g.evaluate("""()=>{useKid(0);const bad=new Set();for(const G in GAMES)for(let l=0;l<5;l++)for(let i=0;i<60;i++){cur=GAMES[G].gen[l]();voiceBad=true;drawQ();if(/^Écoute/.test($('#q').textContent))bad.add(G+(l+1)+$('#q').textContent)}return [...bad]}"""); ok('sans voix : aucune question « Ecoute » sans texte',not r,r)
    def choixvoix():
        V = "()=>{window.dit=[];const V=[['Thomas','fr-FR','t'],['Audrey','fr-FR','a'],['Amélie','fr-CA','m'],['Samantha','en-US','s']].map(v=>({name:v[0],lang:v[1],voiceURI:v[2]}));speechSynthesis.getVoices=()=>window.vide?[]:V;const o=speechSynthesis.speak;speechSynthesis.speak=u=>{dit.push([u.voice&&u.voice.name,u.rate]);o(u)};loadVoices()}"
        g = new([{'name': 'Adam', 'tuto': True}, {'name': 'Lina'}]); g.evaluate(V); g.click('#kidSuivi'); g.evaluate("$('#gateIn').value=gateAns"); g.click('#gateOk'); a = g.inner_text('#sVoiceNow'); g.click('#sVoice summary'); l = g.eval_on_selector_all('#sVoices button', 'x=>x.map(b=>b.firstChild.textContent)')
        ok('espace parents : seulement les voix françaises, France d\'abord', a == 'Automatique' and l == ['Automatique', 'Audrey', 'Thomas', 'Amélie'], [a, l])
        g.click('#sVoices button >> nth=2'); g.wait_for_timeout(100); g.click('#sSpeed button >> nth=0'); g.wait_for_timeout(100); ok('toucher une voix la fait parler et la choisit', g.inner_text('#sVoiceNow') == 'Thomas' and g.evaluate("[dit[0][0],dit.at(-1)]") == ['Thomas', ['Thomas', .7]], g.evaluate('dit'))
        g.click('#sClose'); g.evaluate("dit.length=0"); g.click('.face-b >> nth=1'); g.wait_for_timeout(200); b = g.evaluate("dit[0]"); g.reload(); g.wait_for_timeout(200); g.evaluate(V); g.click('.face-b'); g.wait_for_timeout(200); c = g.evaluate("dit[0]"); ok('la voix choisie sert dans le jeu, pour tous, et reste après fermeture', b == c == ['Thomas', .7], [b, c])
        g.evaluate("()=>{parentOpen=true;openSuivi(0,'guide')}"); g.click('#sVoice summary'); g.click('#sVoices button >> nth=0'); ok('retour à la voix automatique', g.inner_text('#sVoiceNow') == 'Automatique' and g.evaluate("findVoice('fr').name") == 'Audrey'); g.evaluate("()=>{window.vide=true;cfg.fr='t';loadVoices()}"); ok('aucune voix, ou voix choisie supprimée : expliqué, pas de plantage', 'ne propose pas' in g.inner_text('#sVoices') and not g.errs, g.errs)
    def voixenfant():
        g = new([{'name': 'Adam', 'tuto': True}]); E = "()=>{window.dit=[];const o=speechSynthesis.speak;speechSynthesis.speak=u=>{dit.push([u.lang,u.pitch]);o(u)}}"; g.evaluate(E); g.evaluate("()=>{parentOpen=true;openSuivi(0,'kids')}"); g.click('#sVoice summary'); g.click('#sTone button >> nth=1'); g.wait_for_timeout(100); a = g.evaluate("dit.at(-1)[1]"); t = g.inner_text('#sVoiceNow')
        g.reload(); g.wait_for_timeout(250); g.evaluate(E); g.evaluate("()=>{useKid(0);speak([['Trouve','fr'],['dog','en']])}"); g.wait_for_timeout(100); b = g.evaluate('dit'); ok('voix « Enfant » : plus aiguë, en français et en anglais, et gardée', a == 1.6 and 'enfant' in t and [x[1] for x in b] == [1.6, 1.6], [a, t, b])
        g.evaluate("()=>{parentOpen=true;openSuivi(0,'kids')}"); g.click('#sVoice summary'); g.click('#sTone button >> nth=2'); g.reload(); g.wait_for_timeout(200); c = g.evaluate('cfg.pitch'); g.evaluate("()=>{parentOpen=true;openSuivi(0,'kids')}"); g.click('#sVoice summary'); g.click('#sTone button >> nth=0'); ok('« Tout petit » gardé, puis retour à « Adulte »', c == 1.9 and g.evaluate('cfg.pitch') == 1.2 and not g.errs, [c, g.errs])
    ENT = "()=>{window.dit=[];const o=speechSynthesis.speak;speechSynthesis.speak=u=>{dit.push(u.text);o(u)}}"
    def ecoute():
        g = new([{'name': 'Adam', 'tuto': True}, {'name': 'Lina', 'tuto': True}], {'mm_son': 0}); g.evaluate(ENT); g.click('.face-b')
        def bon(): g.wait_for_timeout(500); g.evaluate("()=>{tapT=0;const m=dit.filter(x=>/^(Coucou|Bravo) ! Touche/.test(x)).at(-1);const e=ANIMALS.find(a=>m.endsWith(' '+a[0]+'.')||m.endsWith('Touche '+a[0]+'.'));const i=sc.opts.findIndex(o=>o.e===e[1]);$('#scCards').children[i].click()}")
        q = g.inner_text('#scText'); bon(); un = g.evaluate("JSON.parse(localStorage.mm_son)"); bon(); g.wait_for_selector('#guide.on', timeout=8000); ok('test d\'écoute : 2 animaux, sans écrire la réponse, puis le jeu', q == 'Écoute bien !' and un == 0 and g.evaluate("localStorage.mm_son") == '1')
        g.reload(); g.wait_for_timeout(200); g.click('.face-b >> nth=1'); g.wait_for_timeout(300); ok('test d\'écoute : une seule fois par téléphone', g.evaluate(scr) == 'guide')
        g.evaluate("()=>{parentOpen=true;$('#openSettings').click();$('#testSound').click()}"); g.wait_for_timeout(200); ok('test d\'écoute : à refaire dans les réglages', g.inner_text('#scText') == 'Écoute bien !')
        g.evaluate("()=>{tapT=0;$('#scCards').children[sc.opts.findIndex(o=>String(o.go).includes('soundHelp')&&!String(o.go).includes('pair'))].click()}"); g.wait_for_timeout(500); t = g.inner_text('#scText'); g.evaluate("()=>{tapT=0;$('#scCards').children[1].click()}"); g.wait_for_timeout(500); g.evaluate("()=>{useKid(0);guided=true;gameId='lettres';startLevel(1)}"); g.wait_for_function('!locked', timeout=20000); g.wait_for_timeout(500)
        ok('mauvaise réponse : « Monte le son », puis jouer sans le son avec tout écrit', 'Monte le son' in t and g.inner_text('#q').startswith('Où est la lettre') and g.is_visible('#sub'), [t, g.inner_text('#q')])
        g = new([{'name': 'Adam'}], {'mm_son': 0}); g.evaluate(ENT); g.click('.face-b'); g.wait_for_timeout(200); g.evaluate("()=>{nud();nud()}"); g.wait_for_timeout(200); ok('aucune réponse : « Monte le son »', 'Monte le son' in g.inner_text('#scText') and not g.errs, g.errs)
    def nentendspas():
        g = new([{'name': 'Adam', 'tuto': True}]); g.evaluate("()=>{useKid(0);guided=true;gameId='lettres';startLevel(1)}"); g.wait_for_function('!locked', timeout=20000); a = g.inner_text('#q'); g.click('#noHear'); g.wait_for_timeout(100); b = g.inner_text('#q'); c = g.inner_text('#compl'); g.evaluate("document.querySelector('[data-ok]').click()"); g.wait_for_timeout(100); s = g.evaluate("[stars,qi,agg(prof,0,6).q]"); g.wait_for_function('!locked&&qi===1', timeout=20000); d = g.inner_text('#q')
        ok('« Je n\'entends pas » : écrit cette question seulement, étoiles gardées, suivi pas faussé', a == d == 'Écoute et trouve la lettre' and b.startswith('Où est la lettre') and 'adulte de lire' in c and s == [2, 1, 0], [a, b, c, s, d])
        g.evaluate("STORIES[0].play()"); g.wait_for_timeout(200); g.click('#scNoHear'); ok('« Je n\'entends pas » dans une histoire : tout est écrit', 'chapeau magique !' in g.inner_text('#scText') and not g.errs, g.inner_text('#scText'))
    def rappel():
        P1 = {'lettres': {'open': 2, 'best': {'1': 5}, 'v3': 1}}; vis = "$('#remind').classList.contains('on')"; g = new([{'name': 'Adam'}]); a = g.evaluate(vis); g = new([{'name': 'Adam', 'prog': P1}]); ok('rappel : pas avant le premier niveau réussi, puis visible', not a and g.evaluate(vis))
        g.click('#remind'); v = g.evaluate("$('#gate').classList.contains('on')"); g.evaluate("$('#gateIn').value=gateAns"); g.click('#gateOk'); s = g.evaluate(scr); g.click('#prLater'); g.wait_for_timeout(100); n = g.evaluate(vis)
        J = "n=>{useKid(0);for(let i=1;i<=n;i++){const d=new Date();d.setDate(d.getDate()+i);prof.days[dayStr(d)]={[DEV]:{t:60,q:1,ok:1,er:0,fx:0,g:{},a:{}}}}saveKids();openKids(true);return "+vis+"}"
        ok('rappel : calcul, puis « Plus tard » → revient après 3 jours de jeu', v and s == 'protege' and not n and not g.evaluate(J, 2) and g.evaluate(J, 3), [v, s, n])
        g.evaluate("()=>{later1();openKids(true)}"); x = g.evaluate(vis); g.evaluate("()=>{const m=load('mm_rappel');m.t-=8*864e5;store('mm_rappel',m);openKids(true)}"); y = g.evaluate(vis); creer(g); g.evaluate("openKids(true)"); ok('ensuite une fois par semaine, et plus jamais avec un code famille', not x and y and not g.evaluate(vis), [x, y])
    def accord():
        g = new([{'name': 'Adam', 'say': 'Adame', 'stars': 9}, {'name': 'Lina'}]); DB.clear(); serveur(g); g.evaluate("()=>{window.appels=0;const s=srv;srv=(...a)=>{appels++;return s(...a)};parentOpen=true;$('#openSettings').click();$('#famNew').click()}"); t = g.inner_text('#accord'); g.click('#acGo'); g.wait_for_timeout(300); e = g.inner_text('#acErr')
        ok('accord : tout est expliqué, et rien ne part sans la case cochée', all(m in t for m in ('Ce qui sera envoyé', 'Pourquoi', 'Un an', 'jusqu\'à 7 jours dans les copies de secours', 'Comment effacer', 'surnom')) and 'Coche' in e and g.evaluate('appels') == 0 and not DB, e)
        g.fill('#acKids input >> nth=0', 'Loulou'); g.check('#acOk'); g.click('#acGo'); g.wait_for_timeout(1500); j = json.dumps(DB, ensure_ascii=False); ok('surnom : le vrai prénom et sa prononciation ne partent jamais', 'Loulou' in j and 'Adam' not in j and g.evaluate("[kids[0].name,kids[0].stars,!!fam].join()") == 'Loulou,9,true', j[:200])
        g = new([{'name': 'Adam'}]); serveur(g); g.evaluate("()=>{parentOpen=true;$('#openSettings').click();$('#famNew').click()}"); g.click('#acNo'); ok('refus : retour, aucun code créé', g.evaluate(scr) == 'settings' and not g.evaluate('!!fam')); g.evaluate("$('#famHave').click()"); ok('rejoindre une famille demande aussi l\'accord', g.evaluate(scr) == 'accord'); g = new([]); g.click('#pFam'); g.check('#acOk'); g.click('#acGo'); ok('premier lancement : accord puis code', g.evaluate(scr) == 'famille' and not g.errs, g.errs)
    def rembourse():
        P = [new([{'name': 'Adam', 'stars': 50}])]; creer(P[0])
        for _ in range(2): x = new(); joindre(x); P.append(x)
        sync(*P, *P)
        for x, n in zip(P, (0, 0, 1)): x.evaluate("n=>{useKid(0);clearTimeout(famT);openShop();$('#shop').children[n].click();clearTimeout(famT)}", n)
        for _ in range(3): sync(*P)
        v = [x.evaluate("[kids[0].stars,kids[0].owned.length,kids[0].don]") for x in P]; ok('même objet acheté sur 2 téléphones : payé une seule fois', v == [[30, 2, 0]] * 3, v)
        for x in P: x.reload(); x.wait_for_timeout(150)
        ok('  et ça reste juste après fermeture', all(x.evaluate("kids[0].stars") == 30 for x in P))
    def promesses(): # chaque phrase de la page « Vie privée » et de l'écran d'accord
        S7 = "Les données effacées peuvent rester jusqu'à 7 jours dans les copies de secours, puis elles disparaissent."; g = new([{'name': 'Adam'}, {'name': 'Lina'}]); g.click('#kids .confL'); t = g.inner_text('#confid'); g.click('#cfBack'); a = g.evaluate(scr)
        g.evaluate("()=>{parentOpen=true;openAccord(()=>{},()=>{});$('#acKids input').value='Loulou';document.querySelector('#accord .confL').click()}"); u = g.inner_text('#accord') if g.is_visible('#accord') else g.evaluate("$('#accord').textContent"); g.click('#cfBack'); ok('les 7 jours sont écrits aux 2 endroits, et le retour garde le surnom tapé', S7 in t and S7 in u and a == 'kids' and g.evaluate(scr) == 'accord' and g.input_value('#acKids input >> nth=0') == 'Loulou', [a, t[:80]])
        ok('vie privée : un vrai contact, sans case vide', 'Veron Elodie' in t and 'veronelodie28@gmail.com' in t and '[' not in t)
        g = new([]); g.click('#profile .confL'); ok('vie privée lisible dès le premier lancement', g.evaluate(scr) == 'confid')
        # rien ne sort du téléphone sans code famille
        c = B.new_context(service_workers='block'); dehors = []; g = c.new_page(); g.on('request', lambda r: None if r.url.startswith((URL, 'data:', 'blob:')) else dehors.append(r.url)); g.add_init_script(VOIX); g.goto(URL); g.evaluate("localStorage.setItem('mm_son','1');localStorage.setItem('mm_kids',JSON.stringify([{name:'Adam'}]))"); g.reload(); g.wait_for_timeout(200)
        g.evaluate("()=>{useKid(0);guided=true;guideMenu('x');goHome();openShop();openPet();STORIES[0].play();gameId='lettres';startLevel(1);parentOpen=true;openSuivi(0,'kids');stars+=5;saveKids();dispatchEvent(new Event('online'));document.dispatchEvent(new Event('visibilitychange'))}"); g.wait_for_timeout(5000); ok('sans code famille : aucun envoi, aucun cookie', not dehors and not c.cookies(), dehors)
        # contenu exact de l'envoi
        g = new([{'name': 'Adam', 'g': 'm'}]); g.evaluate("()=>{useKid(0);gameId='lettres';level=1;cur=letterQ(['A','B','C']);logWrong('lettres',cur.opts,cur.opts.find(x=>!x.ok),true);logAnswer('lettres',cur.label,false,true)}"); creer(g); d = DB['ABCDEFGHJKMN']['data']
        connus = set('name say av hero g stars prog owned wear stats wsLv redo arc now guide tuto tips tipsP rid mis misDay lim ext days hard conf log id act upd ep don buy dev xp'.split()); ok('envoi : seulement ce qui est annoncé', set(d) <= {'v', 'kids', 'gone'} and set(d['kids'][0]) <= connus and not re.search(r'mail|photo|birth|naiss|"age"|iPhone|Mozilla', json.dumps(d)), set(d['kids'][0]) - connus)
        g.evaluate("()=>{parentOpen=true;openProfile(0);$('#pDel').click();$('#pDel').click()}"); sync(g); d = DB['ABCDEFGHJKMN']['data']; ok('enfant supprimé : il ne reste que son numéro', not d['kids'] and len(d['gone']) == 1 and re.fullmatch(r'[a-z0-9]{8,32}', d['gone'][0]), d)
        g = new([{'name': 'Adam', 'stars': 4}]); creer(g); g2 = new(); joindre(g2); g.evaluate("()=>{parentOpen=true;$('#openSettings').click()}"); v = g.is_visible('#famDel') and g.inner_text('#famDel') == "Tout effacer d'internet"; g.evaluate("()=>{$('#famDel').click();$('#famDel').click()}"); g.wait_for_timeout(400); vide = not DB; g2.evaluate("()=>{useKid(0);stars+=1;saveKids()}"); sync(g2, g); ok('« Tout effacer » : immédiat, et l\'autre téléphone ne renvoie rien', v and vide and not DB and g.evaluate(noms) == 'Adam:4' and g2.evaluate(noms) == 'Adam:5', [v, vide, DB])
        g = new([{'name': 'Adam'}]); creer(g); g.evaluate("()=>{parentOpen=true;$('#openSettings').click();$('#famLeave').click();$('#famLeave').click()}"); g.wait_for_timeout(300); ok('« Retirer ce téléphone » n\'efface rien d\'internet, et le dit', bool(DB) and "Rien n'est effacé" in g.inner_text('#famNote'))
    def voixnet():
        N = "l=>{window.dit=[];const V=l.map(v=>({name:v[0],lang:v[1],voiceURI:v[0],localService:v[2]}));speechSynthesis.getVoices=()=>V;const o=speechSynthesis.speak;speechSynthesis.speak=u=>{dit.push([u.text,u.voice&&u.voice.name]);o(u)};loadVoices()}"
        g = new([{'name': 'Adam', 'tuto': True}]); g.evaluate(N, [['Google français', 'fr-FR', False], ['Thomas', 'fr-FR', True], ['Google US', 'en-US', False]]); g.evaluate("()=>{cfg.fr='Google français';useKid(0);speak([['Bonjour Adam','fr'],['dog','en']])}"); g.wait_for_timeout(100); a = g.evaluate('dit'); g.evaluate("()=>{parentOpen=true;openSuivi(0,'kids')}"); ok('voix par internet : jamais utilisée, ni proposée', a == [['Bonjour Adam', 'Thomas']] and 'Google' not in g.evaluate("$('#sVoices').textContent"), a)
        g = new([{'name': 'Adam', 'tuto': True}]); g.evaluate(N, [['Google français', 'fr-FR', False]]); g.evaluate("()=>{useKid(0);guided=true;gameId='lettres';startLevel(1)}"); g.wait_for_function('!locked', timeout=30000); ok('seulement une voix par internet : on se tait, tout est écrit', g.evaluate('dit') == [] and g.inner_text('#q').startswith('Où est la lettre') and not g.errs, [g.evaluate('dit'), g.inner_text('#q')])
    def deconnexion():
        P1 = {'lettres': {'open': 3, 'best': {'1': 5, '2': 4}, 'v3': 1}}; g = new([{'name': 'Adam', 'stars': 124, 'prog': P1, 'owned': ['👑']}, {'name': 'Lina', 'stars': 38}]); ks = "JSON.stringify(kids)"; av = g.evaluate(ks); vus = "[...document.querySelectorAll('#kidList [data-i]')].map(b=>b.querySelector('.fn').textContent).join()"
        g.click('#kidOff'); ok('déconnecter : réservé aux parents', g.evaluate("$('#gate').classList.contains('on')") and g.evaluate(scr) == 'kids'); g.evaluate("$('#gateIn').value=gateAns"); g.click('#gateOk'); g.click('#dcList button >> nth=0'); g.click('#dcBack'); ok('déconnecté : caché de « Qui joue ? »', g.evaluate(vus) == 'Lina', g.evaluate(vus))
        g.reload(); g.wait_for_timeout(250); ok('  toujours caché après fermeture, et rien n\'est perdu', g.evaluate(vus) == 'Lina' and g.evaluate(ks) == av); g.click('#kidList [data-i]'); g.wait_for_timeout(300); ok('  le bon enfant s\'ouvre', g.evaluate('prof.name') == 'Lina')
        g.reload(); g.wait_for_timeout(250); g.click('#kidOff'); g.evaluate("$('#gateIn').value=gateAns"); g.click('#gateOk'); g.click('#dcAll'); g.click('#dcBack'); ok('tous déconnectés : c\'est expliqué, et on peut revenir', g.evaluate(vus) == '' and g.is_visible('#allOff') and 'Connexion' in g.inner_text('#kidOff'))
        g.click('#kidOff'); g.evaluate("$('#gateIn').value=gateAns"); g.click('#gateOk') if g.evaluate("$('#gate').classList.contains('on')") else None; g.click('#dcAll'); g.click('#dcBack'); ok('reconnectés : tout est revenu, étoiles comprises', g.evaluate(vus) == 'Adam,Lina' and g.evaluate("kids.map(k=>[k.stars,k.owned.length,k.prog.lettres?k.prog.lettres.open:0])") in ([[124, 1, 3], [38, 0, 0]], [[124, 1, 3], [38, 0, 1]]) and not g.errs, g.errs)
        g.evaluate("setOff([kids[0].id])"); creer(g); g2 = new(); joindre(g2); ok('déconnecté ici : reste dans le code famille et visible ailleurs', 'Adam:124' in g2.evaluate(noms) and 'Adam' in g2.evaluate(vus) and 'Adam:124' in g.evaluate(noms))
        for m in ('5', '{"a":1}', '["x",null]', 'pas du json'): g = new([{'name': 'Adam'}]); g.evaluate("m=>localStorage.setItem('mm_off',m)", m); g.reload(); g.wait_for_timeout(150); ok('liste abîmée (' + m + ') : le jeu s\'ouvre', g.evaluate(vus) == 'Adam' and not g.errs, g.errs)
    def ouinon():
        g = new([{'name': 'Adam', 'tuto': True}]); G = "()=>{useKid(0);guided=true;guideMenu('x');askNow.back=null}"; cartes = "[...document.querySelectorAll('#gCards .gt')].map(x=>x.textContent).join()"
        g.evaluate("()=>{window.dit=[];const o=speechSynthesis.speak;speechSynthesis.speak=u=>{dit.push(u.text);o(u)}}"); g.evaluate(G); g.click('#gBack'); g.wait_for_timeout(500); d = ' '.join(g.evaluate('dit')[-3:]); ok('hibou : juste Oui ou Non, et il le dit', g.evaluate(cartes) == 'Oui,Non' and re.search(r'arrêter de jouer \?.*Oui.*ou non \?', d, re.I), [g.evaluate(cartes), d])
        g.click('#gCards button >> nth=1'); g.wait_for_timeout(400); ok('  Non : on continue', g.evaluate(scr) == 'guide' and g.evaluate(cartes) != 'Oui,Non'); g.evaluate(G); g.click('#gBack'); g.wait_for_timeout(400); g.click('#gCards button >> nth=0'); g.wait_for_timeout(400); ok('  Oui : on arrête', g.evaluate(cartes) != 'Oui,Non' or g.evaluate(scr) != 'guide', g.evaluate(scr))
        g = new([{'name': 'Adam', 'tuto': True}]); g.evaluate(G); g.click('#gBack'); g.wait_for_timeout(300); g.evaluate("dispatchEvent(new PopStateEvent('popstate'))"); g.wait_for_timeout(300); ok('  deuxième retour du téléphone = Oui', g.evaluate(scr) == 'kids', g.evaluate(scr))
        for L in (320, 375): g = new([{'name': 'Maximilienne-A', 'stars': 12345, 'owned': ['👑'], 'wear': ['👑']}], vp=(L, 568)); ok(f'écran {L} : en-têtes entiers avec un prénom long', g.evaluate("()=>{const ok=s=>[...document.querySelectorAll(s)].every(e=>{const r=e.getBoundingClientRect();return r.left>=0&&r.right<=innerWidth&&e.scrollWidth<=e.clientWidth+1});const a=ok('.hud button');useKid(0);goHome();return a&&ok('.bar-top > button:not(.who)')&&document.querySelector('.who').getBoundingClientRect().left>=0}"))
        g = new([{'name': 'Adam', 'tuto': True}]); g.evaluate("()=>{useKid(0);guided=true;STORIES[0].play()}"); g.wait_for_timeout(300); g.click('#scBack'); g.wait_for_timeout(300); a = g.evaluate(cartes); g.click('#gCards button >> nth=1'); g.wait_for_timeout(300); ok('  pareil dans une histoire', a == 'Oui,Non' and g.evaluate(scr) == 'scene', [a, g.evaluate(scr)])
    # --- v22 : essais « mode appli » : on imite ce que Capacitor donne au jeu une fois emballé
    APPLI = """(o=>{const J=(k,d)=>{try{return JSON.parse(window.name||'{}')[k]??d}catch{return d}},W=(k,v)=>{const m=JSON.parse(window.name||'{}');m[k]=v;window.name=JSON.stringify(m)};window.vu={dit:[],stop:0,quitte:0,partage:[],pret:o.retard||0,parle:0};let tk=0;const L={};
      if(o.android){Object.defineProperty(window,'speechSynthesis',{value:undefined,configurable:true});delete window.speechSynthesis;delete Window.prototype.speechSynthesis;delete window.SpeechSynthesisUtterance}
      const P={TextToSpeech:{speak:x=>new Promise((ok,ko)=>{if(vu.pret-->0||o.muet)return ko(new Error('Not yet initialized'));const k=++tk;vu.dit.push(x);setTimeout(()=>{if(k===tk)ok()},o.duree||5)}),stop:()=>{tk++;vu.stop++;return Promise.resolve()},getSupportedVoices:()=>Promise.resolve({voices:o.voix||[{lang:'en-US',voiceURI:'en-a',localService:true},{lang:'fr-FR',voiceURI:'fr-net',localService:false},{lang:'fr-FR',voiceURI:'fr-a',localService:true},{lang:'fr-CA',voiceURI:'fr-b',localService:true}]})},
        Preferences:{get:()=>o.prefko?Promise.reject(new Error('x')):Promise.resolve({value:J('copie',null)}),set:x=>{W('copie',x.value);return Promise.resolve()}},App:{addListener:(n,f)=>{L[n]=f;return Promise.resolve({})},exitApp:()=>{vu.quitte++;return Promise.resolve()}},
        Filesystem:{writeFile:x=>{if(o.disque)return Promise.reject(new Error('No space'));vu.fichier=x;return Promise.resolve({uri:'file:///cache/'+x.path})}},Share:{share:x=>{if(o.annule)return Promise.reject(new Error('Share canceled'));vu.partage.push(x);return Promise.resolve({})}}};
      window.retourTel=()=>L.backButton({});const no=o.sans||[];for(const n of no)delete P[n];window.Capacitor={isNativePlatform:()=>true,getPlatform:()=>o.android?'android':'ios',Plugins:P,PluginHeaders:Object.keys(P).map(name=>({name}))}})"""
    def appli(kids=[], store={}, **o):
        o.setdefault('android', True); c = B.new_context(viewport={'width': 390, 'height': 844}, has_touch=True, service_workers='block', accept_downloads=False); c.route('**/*workers.dev/**', lambda r: r.abort()); g = c.new_page(); g.errs = []; g.on('pageerror', lambda e: g.errs.append(str(e)))
        if not o['android']: g.add_init_script(VOIX)
        g.add_init_script(APPLI + '(' + json.dumps(o) + ')'); g.goto(URL); g.evaluate("([k,s])=>{window.name='';mirror=()=>{};localStorage.clear();sessionStorage.clear();localStorage.setItem('mm_son','1');if(k.length)localStorage.setItem('mm_kids',JSON.stringify(k));for(const f in s)localStorage.setItem(f,JSON.stringify(s[f]))}", [kids, store]); g.reload(); g.wait_for_timeout(350); return g
    A1 = [{'name': 'Adam', 'tuto': True}]
    def appli_voix():
        g = appli(A1); g.evaluate("()=>{touched=true;vu.dit=[];window.fini=0;speak([['Bonjour','fr'],['Hello','en']],()=>fini++)}"); g.wait_for_timeout(900); d = g.evaluate("vu.dit.map(x=>[x.text,x.lang,x.voice])"); ok('appli Android : le hibou parle, français puis anglais, voix du téléphone seulement', d == [['Bonjour', 'fr-FR', 2], ['Hello', 'en-US', 0]] and g.evaluate('[fini,voiceOK,voiceBad,speechSynthesis.speaking]') == [1, True, False, False] and not g.errs, [d, g.errs])
        g.evaluate("()=>{parentOpen=true;openSuivi(0,'kids')}"); n = g.evaluate("[...document.querySelectorAll('#sVoices .vopt')].map(b=>b.firstChild.textContent)"); ok('  voix numérotées, aucune en double', len(n) == 3 and len(set(n)) == 3, n)
        g = appli(A1, retard=3); g.evaluate("()=>{touched=true;speak('Coucou')}"); g.wait_for_timeout(2500); ok('  voix lente à démarrer : elle finit par parler', 'Coucou' in g.evaluate("vu.dit.map(x=>x.text)") and not g.evaluate('voiceBad'))
        g = appli(A1, duree=60000); g.evaluate("()=>{window.fini=0;speak('Longue phrase',()=>fini++);speak('Autre',()=>fini++);}"); g.wait_for_timeout(500); a = g.evaluate("[vu.dit.at(-1).text,vu.stop>0,fini]"); g.evaluate('hush()'); ok('  phrase coupée : rien ne continue derrière', a == ['Autre', True, 0] and not g.evaluate('speechSynthesis.speaking'), a)
        g = appli(A1, muet=1); g.evaluate("()=>{touched=true;speak('Un')}"); g.wait_for_timeout(4300); g.evaluate("speak('Deux')"); g.wait_for_timeout(4300); ok('  voix en panne : tout s\'écrit', g.evaluate('voiceBad') and g.is_visible('#sub'), g.evaluate('voiceMiss'))
        g = appli(A1, sans=['TextToSpeech']); g.evaluate("()=>{useKid(0);enter('Bonjour !')}"); g.wait_for_timeout(300); ok('  module de voix absent : le jeu marche et écrit', g.is_visible('#sub') and not g.errs, g.errs)
        g = appli(A1); g.evaluate("()=>{useKid(0);guided=true;gameId='chiffres';startLevel(2)}")
        for i in range(5): g.wait_for_function("!locked", timeout=20000); g.evaluate("document.querySelector('[data-ok]').click()")
        g.wait_for_selector('#stage.on', timeout=20000); ok('  un niveau entier dans l\'appli', g.evaluate("kids[0].stars") == 10 and not g.errs, g.errs)
        g = appli(A1, android=False); g.evaluate("()=>{window.w=0;const o=speechSynthesis.speak;speechSynthesis.speak=u=>{w++;o(u)};speak('Bonjour')}"); g.wait_for_timeout(200); ok('appli iPhone : garde la voix du navigateur', g.evaluate('[w,vu.dit.length]') == [1, 0])
    def appli_memoire():
        g = appli([{'name': 'Adam', 'stars': 40}, {'name': 'Lina', 'stars': 7}]); g.wait_for_timeout(600); g.evaluate("()=>{useKid(0);stars+=2;saveKids()}"); g.wait_for_timeout(600); g.evaluate("localStorage.clear()"); g.reload(); g.wait_for_timeout(900); ok('mémoire vidée par le téléphone : tout revient', g.evaluate(noms) == 'Adam:42 Lina:7' and g.evaluate(scr) == 'kids', g.evaluate(noms))
        g.evaluate("()=>{for(let i=0;i<2;i++){parentOpen=true;openProfile(0);$('#pDel').click();$('#pDel').click()}}"); g.wait_for_timeout(600); g.reload(); g.wait_for_timeout(900); ok('  enfants supprimés : ils ne reviennent pas', g.evaluate('kids.length') == 0, g.evaluate(noms))
        g = appli(A1, prefko=1); ok('  copie illisible : le jeu marche', g.evaluate(noms) == 'Adam:0' and not g.errs, g.errs)
        for v in ('pas du json', '{"mm_kids":"[{}]"}', '{"mm_kids":"5"}', '[]'): g = appli(); g.evaluate("v=>{mirror=()=>{};localStorage.clear();window.name=JSON.stringify({copie:v})}", v); g.reload(); g.wait_for_timeout(700); ok(f'  copie abîmée ({v}) : pas de boucle', g.evaluate(scr) == 'profile' and not g.errs, g.errs)
    def appli_reste():
        S = "()=>{parentOpen=true;$('#openSettings').click();$('#saveFile').click()}"
        g = appli([{'name': 'Zoé', 'stars': 9}]); g.evaluate(S); g.wait_for_timeout(300); f = g.evaluate('vu.fichier'); ok('appli : la sauvegarde donne un vrai fichier', json.loads(f['data'])['kids'][0]['name'] == 'Zoé' and len(g.evaluate('vu.partage')) == 1, f); ok('  texte du jeu installé, sans Safari ni bouton', ('Version ' + re.search(r"mini-malins-v(\d+)'", open(ROOT + '/sw.js', encoding='utf8').read()).group(1)) in g.inner_text('#installHelp') and not g.query_selector('#installBtn'))
        for o in ({'disque': 1}, {'sans': ['Share']}, {'annule': 1}): g = appli(A1, **o); r = g.evaluate("async()=>saveToFile($('#prNote'))"); t = g.evaluate("$('#prNote').textContent"); ok(f'  sauvegarde ratée {o} : on ne dit pas que c\'est fait', r is False and 'bon' not in t and 'téléchargements' not in t, t)
        g = appli(A1); g.evaluate("()=>{useKid(0);guided=false;openMap('lettres')}"); g.evaluate('retourTel()'); a = g.evaluate(scr); g.evaluate('retourTel()'); b = g.evaluate(scr); g.evaluate('retourTel()'); ok('appli : bouton retour, un écran à la fois, puis on quitte', a == 'home' and b == 'kids' and g.evaluate('vu.quitte') == 1, [a, b, g.evaluate('vu.quitte')])
        g = appli(A1, android=False); g.evaluate("()=>{parentOpen=true;openSuivi(0,'kids')}"); ok('appli iPhone : pas de conseil « Safari »', 'Safari' not in g.inner_text('#sBody'))
    def conte():
        H = "()=>{useKid(0);guided=true;askStory();askNow.opts[%d].go()}"
        for i, pas in ((0, 'b'), (1, 'd2'), (2, 'e'), (3, 'd')):
            g = new([{'name': 'Adam', 'tuto': True}, {'name': 'Lina', 'tuto': True}]); g.evaluate("([i,p])=>{store('mm_hist',{[kids[0].id]:[STORIES[i].t,p]})}", [i, pas]); g.reload(); g.wait_for_timeout(200); g.evaluate(H % i); ok(f'histoire {i + 1} : reprise à la bonne page', 'On reprend' in g.evaluate("JSON.stringify(sc.say)") and g.evaluate("talePage()[1]") == pas and not g.errs, g.errs)
            n = 0
            while g.evaluate("sc.bg") != 'fete' and n < 9: n += 1; g.evaluate("()=>{const o=sc.opts.find(o=>o.ok!==false);(o.go||sc.go)()}"); assert 'On reprend' not in g.evaluate("JSON.stringify(sc.say)")
            ok('  jusqu\'à la fin, 5 étoiles, puis elle recommence au début', g.evaluate("[stars,talePage().length]") == [5, 0] and (g.evaluate(H % i) or 'Voici comment on joue' in g.evaluate("JSON.stringify(sc.say)")), g.evaluate("[stars,talePage()]"))
        g.evaluate("()=>{(sc.opts[0].go||sc.go)();}"); g.evaluate("()=>{const o=sc.opts.find(o=>o.ok!==false);(o.go||sc.go)()}"); g.evaluate("()=>{useKid(1);guided=true;askStory();askNow.opts[3].go()}"); ok('  chaque enfant a sa propre page', 'On reprend' not in g.evaluate("JSON.stringify(sc.say)"))
        for m in ('5', '{"a":1}', 'x', 'null'): g = new(A1); g.evaluate("m=>localStorage.setItem('mm_hist',m)", m); g.evaluate(H % 0); ok(f'  repère abîmé ({m})', g.evaluate(scr) == 'scene' and not g.errs, g.errs)
        g = new(A1); g.evaluate("store('mm_hist',{[kids[0].id]:[STORIES[0].t,'constructor']})"); g.evaluate(H % 0); ok('  page inconnue : début', 'Voici comment' in g.evaluate("JSON.stringify(sc.say)"))
    def triche():
        C = '#kidList .face-b >> nth=%d'; oui = lambda g: (g.evaluate("$('#gateIn').value=gateAns"), g.click('#gateOk'), g.wait_for_timeout(250)); gate = "$('#gate').classList.contains('on')"; T2 = [{'name': 'Adam', 'lim': 10, 'tuto': True}, {'name': 'Lina', 'lim': 10, 'tuto': True}, {'name': 'Tom', 'tuto': True}]
        def va(g, n): g.evaluate('openKids(true)'); g.wait_for_timeout(420); g.click(C % n); g.wait_for_timeout(300); return g.evaluate(gate)
        SAUT = "([j,z])=>{const D=Date;window.Date=class extends D{constructor(...a){a.length?super(...a):super(D.now()+j*864e5)}static now(){return D.now()+j*864e5}getTimezoneOffset(){return super.getTimezoneOffset()+z}}}"
        for t in (590, 300, 90):
            g = new(T2); a = va(g, 0); g.evaluate("t=>{dayLog().t=t}", t); b = va(g, 1); ok(f'avatar changé après {t} s de jeu : un adulte confirme', not a and b, [a, b]); oui(g); c = g.evaluate('prof.name'); d = [va(g, 0), va(g, 1)]; ok('  une seule fois par jour et par enfant', c == 'Lina' and d == [False, False] and not g.errs, [c, d, g.errs])
        g.click(C % 2) if g.evaluate(scr) == 'kids' else None; e = va(g, 2); g.click('#gateNo'); ok('  frère sans limite : pareil, et Annuler reste sur « Qui joue ? »', e and g.evaluate(scr) == 'kids')
        g = new([{'name': 'Adam', 'tuto': True}, {'name': 'Lina', 'tuto': True}]); a = va(g, 0); g.evaluate("()=>{dayLog().t=3000}"); ok('  sans limite : on change librement', not a and not va(g, 1))
        g = new(T2); va(g, 0); g.evaluate('()=>{dayLog().t=20}'); ok('  entré par erreur : on ressort sans adulte', not va(g, 1))
        for net in (True, False):
            for j, z in ((1, 0), (-1, 0), (40, 0), (0, -780)):
                g = new(T2); g.evaluate('checkUpdate()'); g.wait_for_timeout(250); va(g, 0); g.evaluate("()=>{dayLog().t=700;playedToday();saveKids()}"); av = g.evaluate('dayStr()'); g.context.set_offline(not net); g.evaluate(SAUT, [j, z]); g.evaluate('openKids(true)'); g.wait_for_timeout(420); g.click(C % 0); g.wait_for_timeout(700); r = g.evaluate("[ended,isOver(prof),$('#scText').textContent]"); att = "C'est fini" if net and not z else 'Demande' if j else "C'est fini"; ok(f'date {j:+d} jour, fuseau {z}, {"avec" if net else "sans"} internet : la limite tient', r[0] and r[1] and r[2].startswith(att) and not g.errs, [r, g.errs])
        g = new(T2); g.evaluate('checkUpdate()'); g.wait_for_timeout(250); va(g, 0); g.evaluate("()=>{dayLog().t=700;playedToday();saveKids()}"); g.context.set_offline(True); g.evaluate(SAUT, [1, 0]); va(g, 0); g.wait_for_timeout(400); a = g.inner_text('#scMore'); g.click('#scMore'); oui(g); ok('vrai nouveau jour sans internet : l\'adulte débloque tout le temps du jour', 'nouveau jour' in a and g.evaluate(scr) == 'guide' and not g.evaluate('isOver(prof)') and g.evaluate('daySecs(prof)') == 0, [a, g.evaluate(scr)]); g.evaluate(SAUT, [1, 0]); va(g, 0); ok('  mais pas pour le jour d\'après', g.evaluate('ended'))
        H = "([n,t])=>{const d=dayBack(n);prof.days[d]={[DEV]:{t,q:0,ok:0,er:0,fx:0,g:{},a:{}}};store('mm_der',{[prof.id]:d});store('mm_jourok',{j:d,z:zone()});saveKids()}"
        g = new(T2); va(g, 0); g.evaluate(H, [1, 700]); g.reload(); g.wait_for_timeout(300); va(g, 0); g.wait_for_timeout(300); ok('lendemain normal avec internet : l\'enfant joue sans rien demander', g.evaluate(scr) == 'guide' and not g.evaluate('ended'), g.evaluate(scr))
        g = new(T2); va(g, 0); g.evaluate(H, [1, 200]); g.reload(); g.context.set_offline(True); g.wait_for_timeout(300); va(g, 0); ok('lendemain sans internet, peu joué la veille : rien demandé', g.evaluate(scr) == 'guide')
        g = new(T2); va(g, 0); g.evaluate(H, [1, 700]); g.evaluate("()=>{lastTouch=Date.now()}"); g.wait_for_timeout(5600); ok('minuit passe pendant une partie, avec internet : on continue', not g.evaluate('ended') and g.evaluate('dayOK()'))
        for m in ('5', 'x', '[1]', '{"j":5,"z":"a"}', '{"ok":5}', 'null'): g = new(T2); g.evaluate("m=>{for(const k of ['mm_joueurs','mm_jourok','mm_der'])localStorage.setItem(k,m)}", m); g.reload(); g.wait_for_timeout(200); va(g, 0); ok(f'  réglage abîmé ({m})', not g.errs and g.evaluate(scr) in ('guide', 'scene'), g.errs)
    def triche_appli():
        def app(net, dec=0):
            g = appli([{'name': 'Adam', 'lim': 10, 'tuto': True}]); vus = []
            g.context.route('**/*workers.dev/**', lambda r: (vus.append(r.request.url), r.fulfill(status=200, content_type='application/json', headers={'Access-Control-Allow-Origin': '*'}, body=json.dumps({'t': int(__import__('time').time() * 1000)})))[1] if net else r.abort()); g.reload(); g.wait_for_timeout(500); return g, vus
        for net in (True, False):
            for j in (1, -1):
                g, vus = app(net); g.click('#kidList .face-b >> nth=0'); g.wait_for_timeout(300); g.evaluate("()=>{dayLog().t=700;playedToday();saveKids()}"); g.evaluate("j=>{const D=Date;window.Date=class extends D{constructor(...a){a.length?super(...a):super(D.now()+j*864e5)}static now(){return D.now()+j*864e5}}}", j); g.evaluate('openKids(true)'); g.wait_for_timeout(420); g.click('#kidList .face-b >> nth=0'); g.wait_for_timeout(700); r = g.evaluate("[ended,isOver(prof),$('#scText').textContent]"); ok(f'appli : date {j:+d} jour, {"avec" if net else "sans"} internet : la limite tient', r[0] and r[1] and r[2].startswith("C'est fini" if net else 'Demande') and not g.errs, [r, g.errs])
                if net: ok('  l\'heure est demandée sans rien envoyer', len(vus) in (1, 2) and all(u.endswith('/heure') for u in vus), vus)
        g = appli([{'name': 'Adam', 'tuto': True}]); v = []; g.on('request', lambda r: v.append(r.url) if 'workers.dev' in r.url else None); g.reload(); g.wait_for_timeout(600); ok('  sans limite : l\'appli ne demande rien à personne', v == [], v)
    def nouveautes():
        g = new([{'name': 'Adam', 'av': '🦔', 'hero': 'Piquant', 'chapitre': {'x': 3}, 'stars': 5}]); creer(g); g2 = new(); joindre(g2); g2.evaluate("()=>{useKid(0);stars+=2;saveKids()}"); sync(g2, g); r = [x.evaluate("[kids[0].av,kids[0].hero,kids[0].chapitre.x,kids[0].stars]") for x in (g, g2)]; ok('nouveauté inconnue : gardée sur les 2 téléphones', r == [['🦔', 'Piquant', 3, 7]] * 2, r)
        r = g.evaluate("""()=>{const t=o=>cleanKid({name:'A',...o});return [t({av:'<img src=x onerror=alert(1)>'}).av===AVATARS[0][0],t({av:'🦔<b>'}).av===AVATARS[0][0],t({av:'🦔',hero:'<b>x</b>'}).hero===AVATARS[0][1],t({av:'1'}).av===AVATARS[0][0],!('gros' in t({gros:'x'.repeat(5000)})),!Object.hasOwn(t(JSON.parse('{"__proto__":{"a":1}}')),'__proto__'),AVATARS.every(a=>t({av:a[0]}).av===a[0])]}"""); ok('  piège caché dans un avatar ou un réglage : refusé', all(r), r)
        g.evaluate("()=>{parentOpen=true;openProfile(0)}"); g.click('#psave'); ok('  modifier le profil garde l\'avatar', g.evaluate('kids[0].av') == '🦔' and not g.errs, g.evaluate('kids[0].av'))
    def couche():
        for vp in ((844, 390), (667, 375), (568, 320), (740, 360)):
            g = new([{'name': 'Maximilien-Al', 'owned': ['👑'], 'wear': ['👑']}], vp=vp); r = []
            for l in (1, 5): g.evaluate("l=>{useKid(0);guided=false;gameId='heure';level=l;good=5;won={pass:true,game:ARC[1]};celebrate(ARC[1]);$('.stage .tip')}", l); g.wait_for_timeout(1500); r.append(g.evaluate("(()=>{const R=e=>e.getBoundingClientRect(),b=R($('#sNext')),t=R($('#sMsg .tip')),n=R($('#sName')),a=R($('#sAv'));return [t.bottom<=b.top+1,b.bottom<=innerHeight,n.top>=0,a.right<=n.left||a.bottom<=n.top]})()"))
            ok(f'Bravo couché {vp[0]}x{vp[1]} : conseil et bouton séparés', all(all(x) for x in r), r)
    def vrai(kids=[], store={}, vp=(390, 844), init='', attente=True): # le jeu tel quel : écran de démarrage et décor 3D
        c = B.new_context(viewport={'width': vp[0], 'height': vp[1]}, has_touch=True, service_workers='block'); c.route('**/*workers.dev/**', lambda r: r.abort()); g = c.new_page(); g.errs = []; g.on('pageerror', lambda e: g.errs.append(str(e))); g.add_init_script(VOIX + ';window.dites=[];(()=>{const o=speechSynthesis.speak;speechSynthesis.speak=u=>{dites.push([Math.round(performance.now()),u.text]);return o.call(speechSynthesis,u)}})();' + init)
        g.add_init_script("(([k,s])=>{if(localStorage.pose)return;localStorage.pose=1;localStorage.setItem('mm_son','1');if(k.length)localStorage.setItem('mm_kids',JSON.stringify(k));for(const f in s)localStorage.setItem(f,JSON.stringify(s[f]))})(" + json.dumps([kids, store]) + ")"); g.goto(URL + '?tout', wait_until='commit')
        if attente: g.wait_for_function("!document.querySelector('#demar')&&typeof starting!=='undefined'&&!starting", timeout=20000)
        return g
    def demarrage():
        A = [{'name': 'Adam', 'tuto': True}, {'name': 'Lina', 'tuto': True}]
        g = vrai(A, attente=False); g.wait_for_selector('#demar'); L = g.evaluate("async()=>{const L=[],t=performance.now();while(document.querySelector('#demar')&&performance.now()-t<14000){L.push([$('#dmN').textContent,+$('#dmP').textContent]);await new Promise(r=>setTimeout(r,60))}return [L,performance.now(),dites]}")
        n = []; [n.append(x[0]) for x in L[0] if x[0] and (not n or n[-1] != x[0])]; q = [x[1] for x in L[0]]; ok('démarrage : 3, 2, 1 et le pourcentage monte à 100', n == ['3', '2', '1'] and q == sorted(q) and q[-1] == 100, [n, q[:3], q[-3:]]); ok('  puis le jeu est là, sans erreur', g.evaluate(scr) == 'kids' and not g.errs, g.errs)
        g.reload(wait_until='commit'); g.wait_for_selector('#demar'); t = g.evaluate("async()=>{const t=performance.now();while(document.querySelector('#demar'))await new Promise(r=>setTimeout(r,40));return performance.now()-t}"); ok('  rechargé : écran court', t < 2500, t)
        ok('  fond sombre avant tout le reste (pas de blanc)', re.search(r'html \{ background: #050310', open(ROOT + '/index.html', encoding='utf8').read()) and json.load(open(ROOT + '/manifest.json', encoding='utf8'))['background_color'] == '#050310')
        g = vrai([], attente=False); g.wait_for_function("!document.querySelector('#demar')", timeout=20000); g.wait_for_timeout(600); d = g.evaluate('dites'); ok('  le hibou attend la fin pour parler, et rien n\'est perdu', not d or d[0][0] > 2900, d[:2])
        c = B.new_context(service_workers='block'); g = c.new_page(); c.route('**/*workers.dev/**', lambda r: r.abort()); c.route('**/img/*.webp', lambda r: None); g.goto(URL + '?tout', wait_until='commit'); g.wait_for_selector('#demar'); g.wait_for_function("!document.querySelector('#demar')", timeout=14000); ok('  images bloquées : le jeu s\'ouvre quand même', True)
        c = B.new_context(java_script_enabled=False); g = c.new_page(); g.goto(URL + '?tout'); ok('  affiché même avant le programme', g.is_visible('#demar'))
    def relief():
        A = [{'name': 'Adam', 'stars': 50, 'tuto': True}, {'name': 'Lina', 'tuto': True}]; D3 = "document.documentElement.classList.contains('d3')"
        g = vrai(A); a = g.evaluate(D3); ok('décor 3D : allumé ici' if a else 'décor 3D : pas de carte graphique, ancien décor', a or g.evaluate("getComputedStyle($('.sky')).display") != 'none')
        if a:
            f = lambda: g.evaluate("()=>new Promise(r=>requestAnimationFrame(()=>{let t='';const x=setInterval(()=>{},9);clearInterval(x);r($('#monde').width>0&&$('#monde').height>0)}))"); ok('  dessiné à la taille de l\'écran', f()); g.set_viewport_size({'width': 844, 'height': 390}); g.wait_for_timeout(500); w = g.evaluate("[$('#monde').width/$('#monde').height,innerWidth/innerHeight]"); ok('  suit le téléphone qui tourne', abs(w[0] - w[1]) < .05, w)
            g.evaluate("()=>{parentOpen=true;show('settings');renderSettings();drawText()}"); g.click('#d3Seg [data-v="0"]'); ok('  « Non » dans les réglages : ancien décor', not g.evaluate(D3) and g.evaluate("getComputedStyle($('.sky')).display") != 'none'); g.click('#d3Seg [data-v="1"]'); ok('  « Oui » : il revient', g.evaluate(D3))
            g.evaluate("$('#monde').getContext('webgl').getExtension('WEBGL_lose_context').loseContext()"); g.wait_for_timeout(400); ok('  carte graphique coupée : ancien décor, jeu intact', not g.evaluate(D3) and not g.errs, g.errs)
        g = vrai(A, init=";HTMLCanvasElement.prototype.getContext=(o=>function(t,...a){return /webgl/.test(t)?null:o.call(this,t,...a)})(HTMLCanvasElement.prototype.getContext);"); ok('  sans carte graphique : ancien décor, aucun plantage', not g.evaluate(D3) and not g.errs, g.errs)
        g = vrai(A, {'mm_3d': 'abc', 'mm_muet': 'abc'}); ok('  réglages abîmés : aucun plantage', not g.errs and g.evaluate(scr) == 'kids' and not g.evaluate('mute'), g.errs)
    def bouton_son():
        A = [{'name': 'Adam', 'stars': 50, 'tuto': True}]
        for vp in ((320, 568), (390, 844), (844, 390), (568, 320)):
            g = new(A, vp=vp); vu = []
            for e in ("openKids(true)", "useKid(0);guideMenu()", "goHome()", "gameId='chiffres';startLevel(1)", "STORIES[0].play()", "openWS('tracer',0)", "parentOpen=true;show('settings');renderSettings();drawText()", "openSuivi(0,'kids')"):
                g.evaluate("()=>{" + e + "}"); g.wait_for_timeout(250); vu.append(g.evaluate("(()=>{const r=$('#sonB').getBoundingClientRect(),x=r.left+r.width/2,y=r.top+r.height/2,e=document.elementFromPoint(x,y);return !!e&&!!e.closest('#sonB')&&r.right<=innerWidth+1})()"))
            ok(f'bouton son : visible et touchable sur tous les écrans {vp[0]}x{vp[1]}', all(vu) and not g.errs, [vu, g.errs]); g.click('#sonB'); g.wait_for_timeout(350); b = g.evaluate("(()=>{const r=$('#sonP').getBoundingClientRect();return r.left>=0&&r.right<=innerWidth+1&&r.top>=0&&r.bottom<=innerHeight})()"); ok('  ouvert, il tient dans l\'écran', b)
        g = new(A); g.evaluate("()=>{window.n=0;const o=speechSynthesis.speak;speechSynthesis.speak=u=>{n++;return o.call(speechSynthesis,u)};window.bips=0;useKid(0);guided=false;gameId='chiffres';startLevel(1)}"); g.click('#sonB'); g.wait_for_timeout(350); g.click('#sonV'); g.wait_for_timeout(200); g.evaluate('n=0'); g.evaluate("say?.('Bonjour')" if False else "speak('Bonjour les enfants')"); g.wait_for_timeout(300)
        ok('son coupé : le hibou ne parle plus, et c\'est écrit', g.evaluate('n') == 0 and 'Bonjour' in g.inner_text('#sub'), [g.evaluate('n'), g.inner_text('#sub')]); ok('  la case des paroles est cochée et bloquée', g.evaluate("$('#sonT').checked&&$('#sonT').disabled"))
        for i in range(5): g.wait_for_function("!locked", timeout=20000); g.evaluate("document.querySelector('[data-ok]').click()")
        g.wait_for_selector('#stage.on', timeout=20000); ok('  un niveau entier se joue sans le son', g.evaluate('n') == 0 and not g.errs, g.evaluate('n')); g.reload(); g.wait_for_timeout(300); ok('  le choix est gardé', g.evaluate('mute') and g.inner_text('#sonB') != '🔊' or g.evaluate('mute'))
        g.evaluate("()=>{useKid(0);STORIES[0].play()}"); g.wait_for_timeout(500); t = g.evaluate("[...document.querySelectorAll('#scText,.sctext')].map(e=>e.textContent).join('')+$('#sub').textContent"); ok('  dans une histoire, le texte est écrit', len(t) > 15, t); g.click('#sonB'); g.wait_for_timeout(350); g.click('#sonV'); ok('  le son revient', not g.evaluate('mute'))
        g.click('#sonT'); ok('  paroles écrites avec le son', g.evaluate('textOn&&!mute') and g.evaluate("JSON.parse(localStorage.mm_ecrit)") == 1); g.evaluate("()=>{parentOpen=true;show('settings');renderSettings();drawText()}"); ok('  le réglage des parents dit pareil', g.evaluate("!!document.querySelector('#textSeg [data-v=\"1\"].sel')")); g.mouse.click(20, 400); g.wait_for_timeout(300); ok('  se referme quand on touche ailleurs', not g.evaluate("$('#son').classList.contains('ouvert')") and not g.errs, g.errs)
    def bouton_glisse():
        A = [{'name': 'Adam', 'stars': 50, 'tuto': True}]; Y = "$('#son').getBoundingClientRect().top"; O = "$('#son').classList.contains('ouvert')"
        def glisse(g, y): b = g.evaluate("(()=>{const r=$('#sonB').getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]})()"); g.mouse.move(*b); g.mouse.down(); [g.mouse.move(b[0] - 40, b[1] + (y - b[1]) * i / 6) for i in range(1, 7)]; g.mouse.up(); g.wait_for_timeout(400)
        D = "(()=>{const s=$('#son').getBoundingClientRect(),b=$('#sonB').getBoundingClientRect();return s.top>=0&&s.bottom<=innerHeight&&b.right<=innerWidth+1&&b.right>innerWidth-6})()"
        for vp in ((390, 844), (568, 320)):
            g = new(A, vp=vp); a = g.evaluate(Y); glisse(g, vp[1] - 70); b = g.evaluate(Y); ok(f'bouton son : se glisse en bas, reste à droite {vp[0]}x{vp[1]}', b > a + 20 and g.evaluate(D) and not g.evaluate(O), [a, b]); g.reload(); g.wait_for_timeout(300); ok('  sa place est gardée', abs(g.evaluate(Y) - b) < 2, [b, g.evaluate(Y)])
            for y in (-300, vp[1] + 300): glisse(g, y); ok('  jamais hors de l\'écran', g.evaluate(D), y)
            g.wait_for_timeout(400); g.click('#sonB'); g.wait_for_timeout(350); ok('  un simple appui l\'ouvre toujours, en entier', g.evaluate(O) and g.evaluate("(()=>{const s=$('#son').getBoundingClientRect();return s.top>=0&&s.bottom<=innerHeight&&s.left>=0&&s.right<=innerWidth+1})()")); g.set_viewport_size({'width': vp[1], 'height': vp[0]}); g.wait_for_timeout(300); ok('  téléphone tourné : toujours dans l\'écran', g.evaluate("(()=>{const s=$('#son').getBoundingClientRect();return s.top>=0&&s.bottom<=innerHeight})()") and not g.errs, g.errs)
        if not os.environ.get('SAFARI'): # un vrai doigt
            g = new(A); a = g.evaluate(Y); x, y = g.evaluate("(()=>{const r=$('#sonB').getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]})()"); c = g.context.new_cdp_session(g); t = lambda k, v: c.send('Input.dispatchTouchEvent', {'type': k, 'touchPoints': [{'x': x, 'y': v}] if v else []}); t('touchStart', y); [t('touchMove', y - 30 * i) for i in range(1, 8)]; t('touchEnd', 0); g.wait_for_timeout(400); b = g.evaluate(Y); ok('  au doigt : il suit, sans faire défiler la page ni s\'ouvrir', abs(a - 210 - b) < 12 and g.evaluate('scrollY') == 0 and not g.evaluate(O), [a, b])
            g.touchscreen.tap(x, y - 210); g.wait_for_timeout(400); ok('  au doigt : un appui l\'ouvre', g.evaluate(O))
        for m in ('"x"', '9', '-1', 'null', '[1]', 'zz'): g = new(A); g.evaluate("m=>localStorage.setItem('mm_sony',m)", m); g.reload(); g.wait_for_timeout(200); ok(f'  place abîmée ({m}) : place normale', g.evaluate(D) and not g.errs, g.errs)
    def rangee():
        K = lambda n: [{'name': 'Joueur%d' % i, 'tuto': True} for i in range(n)]; L = "[...document.querySelectorAll('.facerow .face-b')].map(b=>{const r=b.getBoundingClientRect();return [Math.round(r.top),r.left,r.right]})"
        for vp in ((320, 568), (390, 844), (844, 390)):
            for n in (1, 2, 3, 12):
                g = new(K(n), vp=vp); p = g.evaluate(L); d = g.evaluate("(()=>{const R=$('.facerow');return R.scrollWidth-R.clientWidth})()"); w = g.evaluate("document.documentElement.scrollWidth<=innerWidth&&$('#kids').scrollWidth<=$('#kids').clientWidth+1")
                ok(f'{n} joueur(s) sur une seule rangée {vp[0]}x{vp[1]}', len(p) == n and len({x[0] for x in p}) == 1 and w and (d > 20 if n == 12 or n == 3 and vp[0] < 500 else d <= 1 and all(x[1] >= 0 and x[2] <= vp[0] for x in p)) and g.evaluate("(()=>{const f=$('.fdots');return !!f&&f.offsetHeight>0})()") == (d > 1) and not g.errs, [p, d, w, g.errs])
        g = new(K(6)); x, y = g.evaluate("(()=>{const r=document.querySelector('.facerow .face-b').getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]})()")
        if not os.environ.get('SAFARI'):
            c = g.context.new_cdp_session(g); t = lambda k, v: (c.send('Input.dispatchTouchEvent', {'type': k, 'touchPoints': [{'x': v, 'y': y}] if v else []}), g.wait_for_timeout(16)); t('touchStart', 300); [t('touchMove', 300 - 20 * i) for i in range(1, 13)]; t('touchEnd', 0); g.wait_for_timeout(900); a = g.evaluate("$('.facerow').scrollLeft"); ok('  le doigt fait glisser, sans choisir un joueur', a > 100 and g.evaluate(scr) == 'kids', [a, g.evaluate(scr)])
            g.evaluate("drawKids()"); ok('  la rangée ne saute pas quand l\'écran se redessine', abs(g.evaluate("$('.facerow').scrollLeft") - a) < 4, [a, g.evaluate("$('.facerow').scrollLeft")])
        g.evaluate("$('.facerow').scrollLeft=9999"); g.wait_for_timeout(500); ok('  au bout : dernier point allumé', g.evaluate("[...document.querySelectorAll('.fdots i')].findIndex(e=>e.classList.contains('on'))") == 5); g.click('.facerow .face-b >> nth=5'); g.wait_for_timeout(300); ok('  toucher le dernier ouvre bien le sien', g.evaluate('prof.name') == 'Joueur5')
        g = new(K(3)); g.evaluate("()=>{setOff(kids.map(k=>k.id));drawKids()}"); ok('  tous déconnectés : pas de rangée vide', not g.query_selector('.facerow') and g.is_visible('#addKid') and not g.errs)
        g = new(K(6)); g.evaluate("$('.facerow').scrollLeft=9999"); g.wait_for_timeout(300); a = g.evaluate("$('.facerow').scrollLeft"); g.evaluate("()=>{useKid(5);guideMenu()}"); g.wait_for_timeout(300); g.evaluate('openKids(true)'); g.wait_for_timeout(500); ok('  de retour sur « Qui joue ? » : même endroit', a > 100 and abs(g.evaluate("$('.facerow').scrollLeft") - a) < 4 and not g.errs, [a, g.evaluate("$('.facerow').scrollLeft")])
    def failles():
        SAUT = "j=>{const D=Date;window.Date=class extends D{constructor(...a){a.length?super(...a):super(D.now()+j*864e5)}static now(){return D.now()+j*864e5}}}"
        for part in (295, 100, 599):
            g = new([{'name': 'Adam', 'lim': 10, 'tuto': True}]); g.context.set_offline(True); g.evaluate("()=>{localStorage.removeItem('mm_jourok');localStorage.removeItem('mm_nonsur')}"); tot = 0
            for d in range(12):
                g.evaluate("()=>{useKid(0);ended=false}"); n = 0
                while n < part and not g.evaluate('isOver(prof)') and tot < 5000: g.evaluate("()=>{playedToday();countUnsure(5);dayLog().t+=5}"); n += 5; tot += 5
                g.evaluate('saveKids()'); g.evaluate(SAUT, 1)
            ok(f'sans internet, changer la date après {part} s : limite tenue', 595 <= tot <= 610, tot)
        g.evaluate("setDayOK()"); ok('  un adulte ou internet confirme : nouveau jour, tout son temps', not g.evaluate('isOver(prof)') and g.evaluate("unsure(prof)") == 0 and not g.errs, g.errs)
        g = new([{'name': 'Adam', 'lim': 10, 'tuto': True}]); g.evaluate("()=>{useKid(0);localStorage.removeItem('mm_jourok');for(let i=0;i<120;i++){countUnsure(5);dayLog().t+=5}playedToday();prof.ext=[dayStr(),10];saveKids()}"); ok('  10 minutes ajoutées par un adulte : pas de faux doute', not g.evaluate('doubt(prof)||isOver(prof)'))
        for m in ('5', '"x"', '[1]', '{"a":"b"}', 'zz', '{"a":null}'): g = new([{'name': 'Adam', 'lim': 10}]); g.evaluate("m=>localStorage.setItem('mm_nonsur',m)", m); g.reload(); g.wait_for_timeout(150); g.evaluate("()=>{useKid(0);countUnsure(5)}"); ok(f'  réglage abîmé ({m})', not g.errs and not g.evaluate('isOver(prof)'), g.errs)
        g = new([{'name': 'Adam', 'id': 'abcdefgh12', 'stars': 5, 'upd': 1}]); creer(g); g2 = new(); joindre(g2); g.evaluate("()=>{kids[0].name='Adan';kids[0].upd=Date.now()+30*864e5;saveKids()}"); sync(g, g2)
        g2.evaluate("()=>{parentOpen=true;openProfile(0);$('#pname').value='Adam2';$('#psave').click()}"); g2.wait_for_timeout(200); sync(g2, g, g2); n = [g.evaluate('kids[0].name'), g2.evaluate('kids[0].name')]; ok('téléphone en avance : le prénom changé ailleurs passe', n == ['Adam2', 'Adam2'], n)
        g2.evaluate("()=>{parentOpen=true;openSuivi(0,'kids');document.querySelector('#sLim [data-v=\"15\"]').click()}"); sync(g2, g); ok('  la limite de temps aussi', g.evaluate('kids[0].lim') == 15, g.evaluate('kids[0].lim'))
        g = new([{'name': 'Adam', 'id': 'abcdefgh12'}]); creer(g); sync(g); g.wait_for_timeout(300); n = g.evaluate("async()=>{fam.dirty=false;const o=srv,L=[];srv=async(f,b)=>{L.push(f);if(f==='lire')await new Promise(r=>setTimeout(r,300));return o(f,b)};const p=famSync();await new Promise(r=>setTimeout(r,60));kids[0].lim=20;kids[0].upd=stamp(kids[0].upd);saveKids();await p;const d=fam.dirty;await famSync();return [d,L,fam.dirty]}"); ok('changement fait pendant une lecture du serveur : envoyé ensuite', n[0] is True and 'ecrire' in n[1] and n[2] is False, n)
        g = new([{'name': 'Adam', 'tuto': True}]); g.click('#kidEdit'); q = []; att = []
        for i in range(12): q.append(g.inner_text('#gateQ')); g.evaluate("()=>{$('#gateIn').value=1;$('#gateOk').click()}"); w = g.evaluate("Math.round((gateWait-Date.now())/6e4)"); (att.append(w), g.evaluate("gateWait=0")) if w > 0 else None
        ok('verrou : nouveau calcul à chaque erreur', all(q[i] != q[i + 1] for i in range(11)), q); ok('  attente de plus en plus longue', att == [1, 3, 5, 10], att); g.evaluate("()=>{$('#gateIn').value=gateAns;$('#gateOk').click()}"); ok('  le bon calcul ouvre et remet à zéro', g.evaluate('parentOpen&&gateN===0'))
        g = new([{'name': 'Adam', 'tuto': True}]); g.click('#kidEdit'); g.wait_for_timeout(300); vu = []
        for i in range(14): g.keyboard.press('Tab'); vu.append(g.evaluate("(()=>{const e=document.activeElement;return e.closest('#gate')||e===document.body?'':(e.id||e.className)})()"))
        ok('verrou : au clavier, on ne passe pas derrière', not any(vu), vu)
        g = new([{'name': 'Adam', 'id': 'abcdefgh12'}]); g.evaluate("async()=>{const f=new File([JSON.stringify({app:'mini-malins',v:1,kids:[{name:'A',id:'abcdefgh12',stars:5},{name:'B',id:'abcdefgh12',stars:9}]})],'a');await $('#filePick').onchange({target:{files:[f]}});$('#loadOk').onclick()}"); ok('fichier trafiqué : deux identités, rien de perdu', g.evaluate("new Set(kids.map(k=>k.id)).size===2&&kids.map(k=>k.name+k.stars).join()==='A5,B9'"), g.evaluate("kids.map(k=>k.id+k.name)"))
        ok('aucune ombre recalculée sur un dessin qui bouge', g.evaluate("()=>{useKid(0);const L=[];for(const f of [()=>openKids(true),guideMenu,goHome,openShop,()=>STORIES[0].play()]){f();for(const e of document.querySelectorAll('.screen.on *')){const c=getComputedStyle(e);if(/tourne|flotte/.test(c.animationName)&&c.filter!=='none')L.push(e.className)}}return L.length}") == 0)
    NEUFS = (failles, rangee, bouton_glisse, demarrage, relief, bouton_son, appli_voix, appli_memoire, appli_reste, conte, triche, triche_appli, nouveautes, couche)
    for f in NEUFS + (() if os.environ.get('NEUFS') else (deconnexion, ouinon, promesses, voixnet, ecoute, nentendspas, rappel, accord, rembourse, voixenfant, choixvoix, retour, longue_vie, sansvoix_complet, tracer, atteignable, fond, images, dette, langue, suivi, milieu, coupure, fichier, abime, fenetres, muet, victoire, lourd, questions, reprise, verrou, textes, limite, etoiles, homonymes, seul, horsligne, niveau, hasard)): essai(f)
print(f'\n{sum(R)} OK sur {len(R)}'); sys.exit(0 if all(R) else 1)
