"""Essais de Mini Malins. À lancer avant chaque mise à jour : python3 tests/casse.py [dossier du jeu]
Tout doit être OK, sinon on ne publie pas. Une erreur trouvée = un essai ajouté ici. Rien n'est envoyé au vrai serveur."""
import sys, os, re, threading, functools, http.server
from playwright.sync_api import sync_playwright
ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), '..'))
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(s, *a, **k): super().__init__(*a, directory=ROOT, **k)
    def log_message(s, *a): pass
    def do_GET(s):
        if s.path.split('?')[0] in ('/', '/index.html'): # on retire les accolades autour du script pour pouvoir l'inspecter
            h = open(ROOT + '/index.html', encoding='utf8').read().replace('<script>\n{\n', '<script>\n', 1); i = h.rindex('\n}\n</script>'); b = (h[:i] + h[i+2:]).encode()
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
with sync_playwright() as p:
    B = p.webkit.launch() if os.environ.get('SAFARI') else p.chromium.launch(executable_path=os.environ.get('CHROME', '/usr/bin/google-chrome'), args=['--no-sandbox'])
    def new(kids=[], store={}, ua=None, vp=(390, 844)):
        c = B.new_context(viewport={'width': vp[0], 'height': vp[1]}, has_touch=True, service_workers='block', **({'user_agent': ua} if ua else {})); c.route('**/*supabase.co/**', lambda r: r.abort())
        g = c.new_page(); g.errs = []; g.on('pageerror', lambda e: g.errs.append(str(e))); g.add_init_script(VOIX); g.goto(URL)
        g.evaluate("([k,s])=>{localStorage.clear();if(k.length)localStorage.setItem('mm_kids',JSON.stringify(k));for(const f in s)localStorage.setItem(f,JSON.stringify(s[f]))}", [kids, store]); g.reload(); g.wait_for_timeout(250); return g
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
            g = new([{'name': 'Adam', 'lim': 10}]); g.evaluate("()=>{useKid(0);guided=true;" + a + "}"); g.wait_for_timeout(300); g.evaluate("dayLog().t=795"); g.wait_for_timeout(5400); x = g.evaluate('ended'); g.evaluate("dayLog().t=901"); g.wait_for_timeout(5400); ok(f'limite : {n} pas coupé tout de suite, mais fini après 5 min', not x and g.evaluate('ended'), x)
        g = new([{'name': 'Adam', 'lim': 10}]); g.evaluate("()=>{useKid(0);guided=true;openWS('puzzle',0);dayLog().t=650;startPuz()}"); g.wait_for_timeout(200); ok('limite : pas de nouvelle partie après', g.evaluate('ended'))
    def etoiles():
        g = new([{'name': 'Adam', 'stars': 100}]); creer(g); g2 = new(); joindre(g2); sync(g2, g)
        for x, o in ((g, '🏆'), (g2, '🐉')): x.evaluate("o=>{useKid(0);stars-=100;prof.owned.push(o);saveKids();clearTimeout(famT)}", o)
        sync(g, g2); g2.evaluate("()=>{stars+=10;saveKids()}"); sync(g2, g, g2); ok('étoiles gagnées après un double achat : gardées', g.evaluate(noms) == g2.evaluate(noms) == 'Adam:10', [g.evaluate(noms), g2.evaluate(noms)])
        g.evaluate("()=>{useKid(0);stars+=4;saveKids();clearTimeout(famT)}"); g2.evaluate("()=>{useKid(0);stars+=6;saveKids();clearTimeout(famT)}"); sync(g, g2, g); ok('étoiles des 2 téléphones additionnées', g.evaluate(noms) == g2.evaluate(noms) == 'Adam:20', [g.evaluate(noms), g2.evaluate(noms)])
    def homonymes():
        for b, att in (('#famDiff', 'Adam:10 Adam:30'), ('#famSame', 'Adam:40')):
            g = new([{'name': 'Adam', 'stars': 10}]); creer(g); g2 = new([{'name': 'Adam', 'stars': 30}]); g2.evaluate("()=>{parentOpen=true;openFam('settings')}"); joindre(g2); q = g2.is_visible('#famTwin'); g2.click(b, timeout=2000); g2.wait_for_timeout(700); sync(g2, g); ok(f'même prénom : on demande ({b})', q and g.evaluate(noms) == g2.evaluate(noms) == att, [g.evaluate(noms), g2.evaluate(noms)])
    def seul():
        g = new([{'name': 'Adam'}]); g.evaluate("()=>{parentOpen=true;openProfile(0);$('#pMore').open=true}"); g.click('#pDel', timeout=2000); g.click('#pDel'); g.wait_for_timeout(300); a = g.evaluate("[kids.length," + scr + "]"); g.reload(); g.wait_for_timeout(250); b = g.evaluate('kids.length'); g.fill('#pname', 'Zoé'); g.click('#psave'); g.wait_for_timeout(300); ok('le seul enfant peut être supprimé, puis un autre inscrit', a == [0, 'profile'] and b == 0 and g.evaluate(noms) == 'Zoé:0' and not g.errs, [a, b, g.errs])
    def horsligne():
        c = B.new_context(); c.route('**/*supabase.co/**', lambda r: r.abort()); g = c.new_page(); g.goto(URL); g.evaluate("navigator.serviceWorker.register('sw.js').then(()=>navigator.serviceWorker.ready)"); g.wait_for_timeout(2500); g.reload(); g.goto(URL + 'icon.png'); g.wait_for_timeout(600); c.set_offline(True); g.goto(URL); g.wait_for_timeout(400); ok('hors ligne : le jeu s\'ouvre, même après une image', g.evaluate("!!document.querySelector('#profile')"))
        v = [re.search(r"VERSION = '([^']+)'", open(f'{ROOT}/{f}', encoding='utf8').read()).group(1) for f in ('index.html', 'sw.js')]; ok('même version dans les 2 fichiers', v[0] == v[1], v)
        l = re.findall(r'"((?:img|fonts)/[^"]+)"', open(ROOT + '/sw.js', encoding='utf8').read()); ok('toutes les images existent', all(os.path.exists(f'{ROOT}/{x}') for x in l) and len(l) > 150)
    def niveau():
        g = new([{'name': 'Adam', 'tuto': True}]); g.evaluate("()=>{useKid(0);guided=true;gameId='chiffres';startLevel(2)}")
        for i in range(5): g.wait_for_function("!locked", timeout=20000); g.evaluate("document.querySelector('[data-ok]').click()")
        g.wait_for_selector('#stage.on', timeout=20000); ok('un niveau entier : 10 étoiles, niveau gardé', g.evaluate("JSON.parse(localStorage.mm_kids)[0]").get('stars') == 10 and not g.errs)
        g = new([{'name': 'Adam', 'tuto': True}]); g.evaluate("()=>{useKid(0);gameId='lettres';startLevel(1)}"); g.wait_for_function("!locked", timeout=20000); g.evaluate("document.querySelector('.choice:not([data-ok])').click()"); ok('confusions de lettres toujours vues par les parents', g.evaluate("Object.keys(prof.conf).length") == 1)
    def hasard():
        for vp in ((320, 568), (390, 844)):
            g = new([{'name': 'Adam', 'stars': 200, 'lim': 60}, {'name': 'Lina'}], vp=vp); g.evaluate("""async()=>{const w=ms=>new Promise(r=>setTimeout(r,ms));for(let i=0;i<2500;i++){const a=[...document.querySelectorAll('button')].filter(b=>b.offsetParent&&!['loadFile','saveFile','installBtn','famNew'].includes(b.id));if($('#gate').classList.contains('on')&&Math.random()<.5)$('#gateIn').value=gateAns;if($('#pname').offsetParent&&!$('#pname').value)$('#pname').value='Tom';tapT=0;const b=a[Math.floor(Math.random()*a.length)];if(b)b.click();if(Math.random()<.05)dispatchEvent(new PopStateEvent('popstate'));await w(6)}}"""); ok(f'2500 touches au hasard, écran {vp[0]}', not g.errs, set(g.errs))
    def abime():
        for v in ('x', -3, 99, {}): g = new([{'name': 'Adam'}], {'mm_cur': v}); ok(f'réglage « dernier enfant » abîmé ({v})', not g.errs and g.evaluate(scr) == 'kids', g.errs)
    def fenetres():
        c = B.new_context(service_workers='block'); c.route('**/*supabase.co/**', lambda r: r.abort()); a = c.new_page(); a.add_init_script(VOIX); a.goto(URL); a.evaluate("localStorage.setItem('mm_kids',JSON.stringify([{name:'Adam',stars:10}]))"); a.reload(); a.wait_for_timeout(200)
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
    for f in (abime, fenetres, muet, victoire, lourd, questions, reprise, verrou, textes, limite, etoiles, homonymes, seul, horsligne, niveau, hasard): essai(f)
print(f'\n{sum(R)} OK sur {len(R)}'); sys.exit(0 if all(R) else 1)
