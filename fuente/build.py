import re, subprocess, json, os, tempfile
# Rutas relativas al repo: lee de fuente/ y escribe el compilado en la raíz.
FUENTE=os.path.dirname(os.path.abspath(__file__))
RAIZ=os.path.dirname(FUENTE)
SRC=os.path.join(FUENTE,'index.html')
OUT=os.path.join(RAIZ,'index.html')
TMP=tempfile.mkdtemp(prefix='carniceria-build-')
NM=os.path.join(FUENTE,'node_modules')
s=open(SRC,encoding='utf-8').read()

# 1. CSS: sustituir por la versión compatible
css=open(os.path.join(FUENTE,'compat.css'),encoding='utf-8').read()
s,n=re.subn(r'<style>.*?</style>','<style>\n'+css.replace('\\','\\\\')+'</style>',s,count=1,flags=re.S)
assert n==1

# 2. JS
m=re.search(r'<script>(.*?)</script>',s,re.S)
js=m.group(1)
def rep(old,new):
    global js
    assert js.count(old)==1,("COUNT",js.count(old),old[:70])
    js=js.replace(old,new)

rep("var fmtEur = new Intl.NumberFormat('es-ES',{style:'currency',currency:'EUR'});\nvar eur = function(n){return fmtEur.format(n||0)};",
"""function fmtNum(n,dec){
  var neg=n<0;n=Math.abs(n);
  var p=n.toFixed(dec).split('.'),i=p[0].replace(/\\B(?=(\\d{3})+(?!\\d))/g,'.');
  if(neg&&/^[0.,]*$/.test(i+(p[1]||'')))neg=false;
  return (neg?'-':'')+i+(dec?','+p[1]:'');
}
var eur = function(n){return fmtNum(n||0,2)+' €'};""")
js,k=re.subn(r"var qfmt = function\(n,kind\)\{.*?\n\};",
"""var qfmt = function(n,kind){
  n=n||0;
  if(kind==='kg'){
    if(Math.abs(n)<1)return fmtNum(Math.round(n*1000),0)+' g';
    var t=Math.abs(n).toFixed(3).replace(/\\.?0+$/,'').replace('.',',');
    return (n<0?'-':'')+t+' kg';
  }
  return fmtNum(n,0)+' ud';
};""",js,count=1,flags=re.S)
assert k==1
rep("var dayOf = function(t){return new Date(t).toLocaleDateString('sv-SE')};",
"var dayOf = function(t){var d=new Date(t),m=d.getMonth()+1,dd=d.getDate();return d.getFullYear()+'-'+(m<10?'0':'')+m+'-'+(dd<10?'0':'')+dd};")
rep("var hhmm = function(t){return new Date(t).toLocaleTimeString('es-ES',{hour:'2-digit',minute:'2-digit'})};",
"var hhmm = function(t){var d=new Date(t),h=d.getHours(),m=d.getMinutes();return (h<10?'0':'')+h+':'+(m<10?'0':'')+m};")
assert 'var(--ink)' in js
js=js.replace('var(--ink)','#1c2127')
assert 'var(--' not in js, re.findall(r'var\(--[a-z-]+\)',js)
assert 'Intl' not in js and 'toLocale' not in js.replace('localeCompare','')

poly="""(function(){
  if(!Object.assign){Object.assign=function(t){for(var i=1;i<arguments.length;i++){var s=arguments[i];if(s)for(var k in s)if(Object.prototype.hasOwnProperty.call(s,k))t[k]=s[k]}return t}}
  if(!Array.from){Array.from=function(x){var r=[];if(x&&typeof x.forEach==='function'){x.forEach(function(v){r.push(v)})}else if(x){for(var i=0;i<x.length;i++)r.push(x[i])}return r}}
  if(!Array.prototype.find){Array.prototype.find=function(f,th){for(var i=0;i<this.length;i++){if(f.call(th,this[i],i,this))return this[i]}return undefined}}
  var EP=window.Element&&Element.prototype;
  if(EP&&!EP.matches){EP.matches=EP.webkitMatchesSelector||EP.msMatchesSelector||EP.mozMatchesSelector}
  if(EP&&!EP.closest){EP.closest=function(s){var e=this;while(e&&e.nodeType===1){if(e.matches(s))return e;e=e.parentElement}return null}}
})();
"""
rep("(async function(){",poly+"(async function(){")
open(os.path.join(TMP,'app.src.js'),'w',encoding='utf-8').write(js)

# 3. Babel -> ES5
cfg={"presets":[[os.path.join(NM,"@babel","preset-env"),{"targets":{"chrome":"38"}}]],"sourceType":"script","compact":False}
json.dump(cfg,open(os.path.join(TMP,'babel.config.json'),'w'))
def babel(inp,outp):
    r=subprocess.run([os.path.join(NM,'.bin','babel'),inp,'-o',outp,'--config-file',os.path.join(TMP,'babel.config.json')],capture_output=True,text=True,cwd=FUENTE)
    assert r.returncode==0,r.stderr
babel(os.path.join(TMP,'app.src.js'),os.path.join(TMP,'app.es5.js'))
es5=open(os.path.join(TMP,'app.es5.js'),encoding='utf-8').read()
rt=open(os.path.join(NM,'regenerator-runtime','runtime.js'),encoding='utf-8').read()
assert '</script' not in es5.lower() and '</script' not in rt.lower()
full=rt+"\n"+es5
open(os.path.join(TMP,'full.js'),'w',encoding='utf-8').write(full)
s=s[:m.start(1)]+"\n"+full.replace('\\','\\\\')+"\n"+s[m.end(1):]
# reemplazo seguro (sin interpretar escapes)
s2=open(SRC,encoding='utf-8').read()
a=re.search(r'<style>.*?</style>',s2,re.S); b=re.search(r'<script>(.*?)</script>',s2,re.S)
final=s2[:a.start()]+'<style>\n'+css+'</style>'+s2[a.end():b.start()]+'<script>\n'+full+'\n</script>'+s2[b.end():]
open(OUT,'w',encoding='utf-8').write(final)

# sw.js
babel(os.path.join(FUENTE,'sw.js'),os.path.join(RAIZ,'sw.js'))
print('built',len(final),'bytes')
