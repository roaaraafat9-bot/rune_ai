"""
RUNE - دفتر ملاحظات للرسم والكتابة (زي تطبيقات النوتس في الآيباد).

صفحة HTML واحدة بتشتغل جوه Streamlit من غير أي مكتبة زيادة:
أقلام وهايلايتر وأستيكة وأشكال ونص وألوان وصفحات وتراجع وحفظ كصورة.
الرسم بيتحفظ تلقائي في متصفح الطالبة (لو المتصفح بيسمح).
"""

TEMPLATE = r"""<!doctype html>
<html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
html,body{margin:0;background:__BG__;color:__TEXT__;font-family:system-ui,Segoe UI,Arial,sans-serif}
#bar{display:flex;flex-wrap:wrap;gap:6px;padding:8px;background:__SURFACE__;border:1px solid __BORDER__;border-radius:12px;margin-bottom:8px;align-items:center}
.grp{display:flex;gap:4px;align-items:center;flex-wrap:wrap;padding-right:8px;border-right:1px solid __BORDER__}
.grp:last-child{border-right:0}
button,select{font:inherit;color:__TEXT__;background:__BG__;border:1px solid __BORDER__;border-radius:8px;padding:6px 9px;cursor:pointer;min-width:36px}
button.on{background:__ACCENT__;color:#fff;border-color:__ACCENT__}
.sw{width:24px;height:24px;min-width:24px;padding:0;border-radius:50%;border:2px solid transparent}
.sw.on{border-color:__TEXT__;background:var(--c)!important}
input[type=color]{width:34px;height:30px;padding:0;border:1px solid __BORDER__;border-radius:8px;background:none}
input[type=range]{width:90px}
#wrap{position:relative;width:100%;border:1px solid __BORDER__;border-radius:12px;overflow:hidden;touch-action:none}
canvas{display:block;width:100%;height:auto;touch-action:none}
#paper{position:absolute;left:0;top:0;width:100%;height:100%}
#ink,#tmp{position:relative}
#tmp{position:absolute;left:0;top:0;pointer-events:none}
#txt{position:absolute;display:none;min-width:120px;resize:none;overflow:hidden;line-height:1.25;border:1px dashed __ACCENT__;background:transparent;outline:none;font-family:inherit;padding:2px;z-index:5}
#pick{position:absolute;z-index:20;background:__SURFACE__;border:1px solid __BORDER__;border-radius:12px;padding:10px;box-shadow:0 8px 24px rgba(0,0,0,.4)}
#pick .row{display:flex;gap:8px;align-items:center;margin-top:8px}
#svpad{display:block;width:220px;height:160px;border-radius:8px;cursor:crosshair;touch-action:none}
#hprev{width:30px;height:30px;border-radius:50%;border:1px solid #888}
#hex{font:inherit;color:__TEXT__;background:__BG__;border:1px solid __BORDER__;border-radius:8px;padding:6px}
input[type=range]#hue{margin-top:8px;accent-color:__ACCENT__}
</style></head><body>
<div id="bar">
 <div class="grp" id="tools">
  <button data-t="pen" class="on" title="Pen">✏️</button>
  <button data-t="hi" title="Highlighter">🖍️</button>
  <button data-t="eraser" title="Eraser">🧽</button>
  <button data-t="line" title="Line">╱</button>
  <button data-t="rect" title="Rectangle">▭</button>
  <button data-t="ellipse" title="Ellipse">◯</button>
  <button data-t="text" title="Text">🔤</button>
 </div>
 <div class="grp" id="colors"></div>
 <div class="grp">
  <button id="cbtn" title="All colors"><span id="cprev" style="display:inline-block;width:18px;height:18px;border-radius:50%;vertical-align:middle;border:1px solid #888;background:#1f6feb"></span> 🎨</button>
  <input type="range" id="size" min="1" max="40" value="4" title="Size">
  <span id="sv">4</span>
 </div>
 <div class="grp">
  <select id="bg" title="Paper">
   <option value="plain">⬜ Plain</option>
   <option value="lines">📏 Lines</option>
   <option value="grid">▦ Grid</option>
   <option value="dots">⋯ Dots</option>
   <option value="dark">⬛ Dark</option>
  </select>
 </div>
 <div class="grp">
  <button id="undo" title="Undo">↩️</button>
  <button id="redo" title="Redo">↪️</button>
  <button id="clear" title="Clear page">🗑️</button>
  <button id="save" title="Save as image">💾</button>
 </div>
 <div class="grp">
  <button id="prev" title="Previous page">◀</button>
  <span id="pg">1/1</span>
  <button id="next" title="Next page">▶</button>
  <button id="add" title="New page">➕</button>
  <button id="del" title="Delete page">✖</button>
 </div>
</div>
<div id="pick" style="display:none">
 <canvas id="svpad" width="220" height="160"></canvas>
 <input type="range" id="hue" min="0" max="360" value="215" style="width:220px">
 <div class="row"><span id="hprev"></span><input id="hex" value="#1f6feb" maxlength="7" size="8"><button id="pok">OK</button></div>
</div>
<div id="wrap">
 <canvas id="paper" width="1400" height="900"></canvas>
 <canvas id="ink" width="1400" height="900"></canvas>
 <canvas id="tmp" width="1400" height="900"></canvas>
 <textarea id="txt" rows="1" dir="auto"></textarea>
</div>
<script>
(function(){
var W=1400,H=900,KEY="rune_notes_v1";
var paper=document.getElementById("paper"),ink=document.getElementById("ink"),tmp=document.getElementById("tmp");
var pctx=paper.getContext("2d"),ctx=ink.getContext("2d"),tctx=tmp.getContext("2d");
var txt=document.getElementById("txt"),wrap=document.getElementById("wrap");
var COLORS=["#111111","#e03131","#f08c00","#2f9e44","#1f6feb","#7048e8","#e64980","#868e96","#ffffff"];
var st={tool:"pen",color:"#1f6feb",size:4,page:0,pages:[{img:null,bg:"plain"}],undo:[],redo:[]};
var drawing=false,sx=0,sy=0,lx=0,ly=0,snap=null;

function store(){try{return window.localStorage}catch(e){return null}}
function persist(){
  var s=store(); if(!s) return;
  try{ st.pages[st.page].img=ink.toDataURL("image/png");
    s.setItem(KEY,JSON.stringify({page:st.page,pages:st.pages,color:st.color,size:st.size})); }catch(e){}
}
function restore(){
  var s=store(); if(!s) return;
  try{ var d=JSON.parse(s.getItem(KEY)||"null");
    if(d&&d.pages&&d.pages.length){st.pages=d.pages;st.page=Math.min(d.page||0,d.pages.length-1);
      if(d.color)st.color=d.color; if(d.size)st.size=d.size;} }catch(e){}
}
function drawPaper(){
  var bg=st.pages[st.page].bg||"plain";
  pctx.clearRect(0,0,W,H);
  pctx.fillStyle=(bg==="dark")?"#1b1f27":"#ffffff"; pctx.fillRect(0,0,W,H);
  var line=(bg==="dark")?"rgba(255,255,255,.12)":"rgba(31,111,235,.18)";
  pctx.strokeStyle=line; pctx.fillStyle=line; pctx.lineWidth=1;
  if(bg==="lines"){for(var y=60;y<H;y+=44){pctx.beginPath();pctx.moveTo(0,y);pctx.lineTo(W,y);pctx.stroke();}}
  if(bg==="grid"){for(var x=0;x<W;x+=44){pctx.beginPath();pctx.moveTo(x,0);pctx.lineTo(x,H);pctx.stroke();}
    for(var y2=0;y2<H;y2+=44){pctx.beginPath();pctx.moveTo(0,y2);pctx.lineTo(W,y2);pctx.stroke();}}
  if(bg==="dots"){for(var a=22;a<W;a+=44){for(var b=22;b<H;b+=44){pctx.beginPath();pctx.arc(a,b,2,0,6.3);pctx.fill();}}}
  document.getElementById("bg").value=bg;
}
function loadPage(){
  ctx.clearRect(0,0,W,H); drawPaper();
  var img=st.pages[st.page].img;
  if(img){var im=new Image();im.onload=function(){ctx.drawImage(im,0,0,W,H)};im.src=img;}
  st.undo=[];st.redo=[];
  document.getElementById("pg").textContent=(st.page+1)+"/"+st.pages.length;
}
function pushUndo(){
  try{st.undo.push(ctx.getImageData(0,0,W,H));if(st.undo.length>30)st.undo.shift();st.redo=[];}catch(e){}
}
function pos(e){
  var r=ink.getBoundingClientRect();
  return [(e.clientX-r.left)*W/r.width,(e.clientY-r.top)*H/r.height];
}
function style(c,tool){
  c.lineCap="round";c.lineJoin="round";
  c.globalAlpha=1;c.globalCompositeOperation="source-over";
  c.strokeStyle=st.color;c.fillStyle=st.color;c.lineWidth=st.size;
  if(tool==="hi"){c.globalAlpha=.35;c.lineWidth=st.size*3;}
  if(tool==="eraser"){c.globalCompositeOperation="destination-out";c.lineWidth=st.size*3;c.strokeStyle="#000";}
}
function shape(c,tool,x0,y0,x1,y1){
  c.beginPath();
  if(tool==="line"){c.moveTo(x0,y0);c.lineTo(x1,y1);}
  if(tool==="rect"){c.rect(x0,y0,x1-x0,y1-y0);}
  if(tool==="ellipse"){c.ellipse((x0+x1)/2,(y0+y1)/2,Math.abs(x1-x0)/2,Math.abs(y1-y0)/2,0,0,6.2832);}
  c.stroke();
}
function commitText(){
  if(txt.style.display!=="block")return;
  var v=txt.value; txt.style.display="none"; txt.value="";
  if(!v.trim())return;
  pushUndo(); style(ctx,"pen");
  var px=Math.max(14,st.size*4+10); ctx.font=px+"px system-ui,Arial,sans-serif";
  ctx.textBaseline="top";
  v.split("\n").forEach(function(line,i){ctx.fillText(line,+txt.dataset.x,+txt.dataset.y+i*px*1.25)});
  persist();
}
ink.addEventListener("pointerdown",function(e){
  e.preventDefault(); var p=pos(e);
  if(st.tool==="text"){
    commitText();
    var r=ink.getBoundingClientRect();
    txt.dataset.x=p[0];txt.dataset.y=p[1];
    txt.style.left=(e.clientX-wrap.getBoundingClientRect().left)+"px";
    txt.style.top=(e.clientY-wrap.getBoundingClientRect().top)+"px";
    txt.style.color=st.color; txt.style.fontSize=(Math.max(14,st.size*4+10)*r.width/W)+"px";
    txt.style.display="block"; txt.focus(); setTimeout(function(){txt.focus()},30); return;
  }
  commitText();
  try{ink.setPointerCapture(e.pointerId)}catch(x){}
  drawing=true;sx=lx=p[0];sy=ly=p[1];
  pushUndo();
  if(st.tool==="pen"||st.tool==="hi"||st.tool==="eraser"){
    style(ctx,st.tool); ctx.beginPath(); ctx.moveTo(sx,sy); ctx.lineTo(sx+0.01,sy+0.01); ctx.stroke();
  }else{ snap=ctx.getImageData(0,0,W,H); }
});
ink.addEventListener("pointermove",function(e){
  if(!drawing)return; e.preventDefault(); var p=pos(e);
  if(st.tool==="pen"||st.tool==="hi"||st.tool==="eraser"){
    style(ctx,st.tool); ctx.beginPath(); ctx.moveTo(lx,ly); ctx.lineTo(p[0],p[1]); ctx.stroke();
    lx=p[0];ly=p[1];
  }else{
    tctx.clearRect(0,0,W,H); style(tctx,"pen"); shape(tctx,st.tool,sx,sy,p[0],p[1]);
  }
});
function up(e){
  if(!drawing)return; drawing=false;
  if(st.tool==="line"||st.tool==="rect"||st.tool==="ellipse"){
    var p=pos(e); tctx.clearRect(0,0,W,H); style(ctx,"pen"); shape(ctx,st.tool,sx,sy,p[0],p[1]);
  }
  ctx.globalAlpha=1;ctx.globalCompositeOperation="source-over";
  persist();
}
ink.addEventListener("pointerup",up);
ink.addEventListener("pointercancel",up);
txt.addEventListener("keydown",function(e){
  if(e.key==="Enter"&&!e.shiftKey){e.preventDefault();commitText();}
});
txt.addEventListener("input",function(){
  txt.rows=Math.max(1,txt.value.split("\n").length);
});
txt.addEventListener("blur",function(){setTimeout(commitText,0)});

function setTool(t){
  commitText(); st.tool=t;
  [].forEach.call(document.querySelectorAll("#tools button"),function(b){b.classList.toggle("on",b.dataset.t===t)});
  ink.style.cursor=(t==="text")?"text":"crosshair";
}
[].forEach.call(document.querySelectorAll("#tools button"),function(b){b.onclick=function(){setTool(b.dataset.t)}});
var cbox=document.getElementById("colors");
COLORS.forEach(function(c){
  var b=document.createElement("button");b.className="sw";b.style.background=c;b.style.setProperty("--c",c);
  b.style.borderColor=(c==="#ffffff")?"#999":"transparent"; b.dataset.c=c;
  b.onclick=function(){setColor(c)}; cbox.appendChild(b);
});
function setColor(c,fromPicker){
  st.color=c; if(!fromPicker&&typeof syncPicker==='function')syncPicker(c);
  var pv=document.getElementById("cprev"); if(pv)pv.style.background=c;
  [].forEach.call(cbox.children,function(b){b.classList.toggle("on",b.dataset.c===c)});
  if(st.tool==="eraser")setTool("pen");
}
var H0=215,S0=.85,V0=.92,svc=document.getElementById("svpad"),svx=svc.getContext("2d"),box=document.getElementById("pick");
function hsv2hex(h,s,v){
  var c=v*s,x=c*(1-Math.abs((h/60)%2-1)),m=v-c,r=0,g=0,b=0;
  if(h<60){r=c;g=x}else if(h<120){r=x;g=c}else if(h<180){g=c;b=x}else if(h<240){g=x;b=c}else if(h<300){r=x;b=c}else{r=c;b=x}
  function t(n){var k=Math.round((n+m)*255).toString(16);return k.length<2?"0"+k:k}
  return "#"+t(r)+t(g)+t(b);
}
function hex2hsv(hx){
  var r=parseInt(hx.substr(1,2),16)/255,g=parseInt(hx.substr(3,2),16)/255,b=parseInt(hx.substr(5,2),16)/255;
  var mx=Math.max(r,g,b),mn=Math.min(r,g,b),d=mx-mn,h=0;
  if(d){ if(mx===r)h=((g-b)/d)%6; else if(mx===g)h=(b-r)/d+2; else h=(r-g)/d+4; h*=60; if(h<0)h+=360; }
  return [h,mx?d/mx:0,mx];
}
function drawSV(){
  svx.fillStyle=hsv2hex(H0,1,1);svx.fillRect(0,0,220,160);
  var gw=svx.createLinearGradient(0,0,220,0);gw.addColorStop(0,"#fff");gw.addColorStop(1,"rgba(255,255,255,0)");
  svx.fillStyle=gw;svx.fillRect(0,0,220,160);
  var gb=svx.createLinearGradient(0,0,0,160);gb.addColorStop(0,"rgba(0,0,0,0)");gb.addColorStop(1,"#000");
  svx.fillStyle=gb;svx.fillRect(0,0,220,160);
  svx.beginPath();svx.arc(S0*220,(1-V0)*160,7,0,6.3);svx.lineWidth=2;svx.strokeStyle="#fff";svx.stroke();
  svx.beginPath();svx.arc(S0*220,(1-V0)*160,8,0,6.3);svx.lineWidth=1;svx.strokeStyle="#000";svx.stroke();
}
function applyPick(){
  var hx=hsv2hex(H0,S0,V0); document.getElementById("hex").value=hx;
  document.getElementById("hprev").style.background=hx; drawSV(); setColor(hx,true);
}
function syncPicker(c){
  if(!/^#[0-9a-f]{6}$/i.test(c))return; var a=hex2hsv(c);
  if(a[1]>0)H0=a[0]; S0=a[1];V0=a[2];
  document.getElementById("hue").value=Math.round(H0);
  document.getElementById("hex").value=c; document.getElementById("hprev").style.background=c;
  document.getElementById("cprev").style.background=c; drawSV();
}
function svPos(e){
  var r=svc.getBoundingClientRect();
  S0=Math.min(1,Math.max(0,(e.clientX-r.left)/r.width)); V0=1-Math.min(1,Math.max(0,(e.clientY-r.top)/r.height)); applyPick();
}
var svDrag=false;
svc.addEventListener("pointerdown",function(e){e.preventDefault();svDrag=true;try{svc.setPointerCapture(e.pointerId)}catch(x){}svPos(e)});
svc.addEventListener("pointermove",function(e){if(svDrag)svPos(e)});
svc.addEventListener("pointerup",function(){svDrag=false});
document.getElementById("hue").oninput=function(){H0=+this.value;applyPick()};
document.getElementById("hex").onchange=function(){
  var v=this.value.trim(); if(v[0]!=="#")v="#"+v;
  if(/^#[0-9a-f]{6}$/i.test(v)){syncPicker(v.toLowerCase());setColor(v.toLowerCase(),true)}
};
document.getElementById("cbtn").onclick=function(){
  if(box.style.display==="block"){box.style.display="none";return}
  var r=this.getBoundingClientRect(); box.style.display="block";
  box.style.top=(r.bottom+window.scrollY+4)+"px"; box.style.left=Math.max(4,Math.min(r.left+window.scrollX,window.innerWidth-250))+"px";
  syncPicker(st.color);
};
document.getElementById("pok").onclick=function(){box.style.display="none"};
var size=document.getElementById("size");
size.oninput=function(){st.size=+this.value;document.getElementById("sv").textContent=this.value;persist()};
document.getElementById("bg").onchange=function(){st.pages[st.page].bg=this.value;drawPaper();persist()};
document.getElementById("undo").onclick=function(){
  commitText(); if(!st.undo.length)return;
  st.redo.push(ctx.getImageData(0,0,W,H)); ctx.putImageData(st.undo.pop(),0,0); persist();
};
document.getElementById("redo").onclick=function(){
  if(!st.redo.length)return;
  st.undo.push(ctx.getImageData(0,0,W,H)); ctx.putImageData(st.redo.pop(),0,0); persist();
};
document.getElementById("clear").onclick=function(){pushUndo();ctx.clearRect(0,0,W,H);persist()};
document.getElementById("save").onclick=function(){
  commitText();
  var c=document.createElement("canvas");c.width=W;c.height=H;var x=c.getContext("2d");
  x.drawImage(paper,0,0);x.drawImage(ink,0,0);
  var a=document.createElement("a");a.download="rune_notes_page"+(st.page+1)+".png";a.href=c.toDataURL("image/png");
  document.body.appendChild(a);a.click();document.body.removeChild(a);
};
function go(n){commitText();persist();st.page=n;loadPage();persist()}
document.getElementById("prev").onclick=function(){if(st.page>0)go(st.page-1)};
document.getElementById("next").onclick=function(){if(st.page<st.pages.length-1)go(st.page+1)};
document.getElementById("add").onclick=function(){
  commitText();persist();
  st.pages.splice(st.page+1,0,{img:null,bg:st.pages[st.page].bg});go(st.page+1);
};
document.getElementById("del").onclick=function(){
  if(st.pages.length===1){ctx.clearRect(0,0,W,H);persist();return}
  st.pages.splice(st.page,1);st.page=Math.min(st.page,st.pages.length-1);loadPage();persist();
};
restore(); size.value=st.size; document.getElementById("sv").textContent=st.size;
setColor(st.color); setTool("pen"); loadPage();
window.__rune_notes=st;
})();
</script></body></html>"""


def build_html(colors=None):
    """صفحة الدفتر بألوان تناسب مود الموقع."""
    colors = colors or {}
    page = TEMPLATE
    for key, token, default in (
        ("bg", "__BG__", "#0b1730"),
        ("surface", "__SURFACE__", "#10213b"),
        ("text", "__TEXT__", "#f0f6ff"),
        ("accent", "__ACCENT__", "#399eff"),
        ("border", "__BORDER__", "#174b83"),
    ):
        page = page.replace(token, str(colors.get(key, default)))
    return page


def render(st, colors=None, height=780):
    import streamlit.components.v1 as components
    components.html(build_html(colors), height=height, scrolling=True)
