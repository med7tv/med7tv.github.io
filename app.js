(function(){
var $=function(s,r){return (r||document).querySelector(s)},$$=function(s,r){return [].slice.call((r||document).querySelectorAll(s))};
function on(id,cls){var el=$(id);if(el)el.classList.toggle("on",cls)}
var m=$("#menuBtn");if(m)m.onclick=function(){$("#drawer").classList.add("on")};
var sb=$("#srchBtn");if(sb)sb.onclick=function(){$("#srch").classList.add("on");setTimeout(function(){$("#q").focus()},50)};
var mb=$("#moreBtn");if(mb)mb.onclick=function(ev){ev.stopPropagation();$("#mm").classList.toggle("on")};
document.addEventListener("click",function(ev){var mm=$("#mm");if(mm&&!ev.target.closest(".more"))mm.classList.remove("on");if(ev.target.id==="drawer")$("#drawer").classList.remove("on")});
$$("[data-close]").forEach(function(b){b.onclick=function(){$("#drawer").classList.remove("on");$("#srch").classList.remove("on");$("#briefp").classList.remove("on")}});
document.addEventListener("keydown",function(ev){if(ev.key==="Escape"){$$("[data-close]").forEach(function(b){b.click()})}});
var bb=$("#briefBtn");if(bb)bb.onclick=function(){$("#briefp").classList.toggle("on")};
var th=$("#thBtn");if(th)th.onclick=function(){var d=document.documentElement.dataset.th==="d";if(d){delete document.documentElement.dataset.th;try{localStorage.th="l"}catch(x){}}else{document.documentElement.dataset.th="d";try{localStorage.th="d"}catch(x){}}};
$$("[data-scroll]").forEach(function(b){b.onclick=function(){var t=$("#tcs");t.scrollBy({left:-300*parseInt(b.dataset.scroll),behavior:"smooth"})}});
var url=location.href.split("#")[0],ttl=document.title;
$$("[data-share]").forEach(function(b){b.onclick=function(){if(navigator.share){navigator.share({title:ttl,url:url}).catch(function(){})}else{window.prompt("انسخ الرابط",url)}}});
$$("[data-copy]").forEach(function(b){b.onclick=function(){var d=function(){b.textContent="تم النسخ"};if(navigator.clipboard){navigator.clipboard.writeText(url).then(d)}else{window.prompt("انسخ الرابط",url)}}});
$$("[data-wa]").forEach(function(a){a.href="https://wa.me/?text="+encodeURIComponent(ttl+" "+url)});
$$("[data-sum]").forEach(function(b){b.onclick=function(){b.parentNode.classList.toggle("off")}});
var pb=$("#pbar"),st=$("#stick");
if(pb){window.addEventListener("scroll",function(){var h=document.documentElement,p=h.scrollTop/(h.scrollHeight-h.clientHeight);pb.style.width=(p*100)+"%";st.classList.toggle("on",h.scrollTop>420)},{passive:true})}
var wx=$("#wx");
if(wx&&window.fetch){fetch("https://api.open-meteo.com/v1/forecast?latitude=35.77&longitude=-5.80&current=temperature_2m,weather_code").then(function(r){return r.json()}).then(function(j){var c=j.current,w=c.weather_code,t=w===0?"صافٍ":w<4?"غائم جزئياً":w<50?"ضباب":w<70?"أمطار":w<80?"ثلوج":"عواصف";wx.textContent="طنجة "+Math.round(c.temperature_2m)+"° "+t}).catch(function(){})}
})();
function runSearch(){
var q=(new URLSearchParams(location.search).get("q")||"").trim(),i=document.getElementById("sq");if(i)i.value=q;
var out=document.getElementById("sr"),c=document.getElementById("sc");
if(!q){c.textContent="اكتب كلمة للبحث.";return}
var ws=q.split(/\s+/),res=(window.IDX||[]).filter(function(a){var s=(a.t+" "+a.d+" "+a.s+" "+a.x);return ws.every(function(w){return s.indexOf(w)>-1})});
c.textContent=res.length+" نتيجة عن: "+q;
out.innerHTML=res.map(function(a){return '<a class="row" href="'+a.u+'"><div><span class="k">'+a.s+'</span><h3>'+a.t+'</h3><p>'+a.d+'</p><small>'+a.dt+'</small></div></a>'}).join("");
}

(function(){var t=document.querySelector(".tt");if(!t)return;var w=document.createElement("div");w.className="tickw";t.parentNode.insertBefore(w,t);w.appendChild(t);t.innerHTML=t.innerHTML+t.innerHTML;t.classList.add("mv")})();

(function(){var sv=document.getElementById("sv");if(!sv)return;
var its=[].slice.call(document.querySelectorAll(".tcs .tc")),R=window.MED7_RINGS||[],k=0,j=0,tmr=null;
var img=document.getElementById("svi"),hh=document.getElementById("svh"),bar=document.getElementById("svbar");
function items(i){var r=R[i];if(r&&r.a&&r.a.length)return r.a;var b=its[i];return [{i:b.dataset.img,t:b.dataset.h,u:b.dataset.href}]}
function stop(){if(tmr){clearTimeout(tmr);tmr=null}}
function close(){stop();sv.classList.remove("on")}
function render(){var a=items(k);if(j>=a.length)return close();var it=a[j];img.src=it.i;img.alt=it.t;hh.textContent=it.t;hh.href=it.u;
if(bar){bar.innerHTML=a.map(function(){return "<i><b></b></i>"}).join("");var bs=[].slice.call(bar.children);
bs.forEach(function(s,x){var b=s.firstChild;b.style.transition="none";b.style.width=(x<j?"100%":"0%")});
var cur=bs[j].firstChild;void cur.offsetWidth;cur.style.transition="width 6s linear";cur.style.width="100%"}
stop();tmr=setTimeout(function(){j++;render()},6000)}
function open(i){k=i;j=0;sv.classList.add("on");render()}
function next(){j++;if(j>=items(k).length){j=0;k=(k+1)%its.length}render()}
function prev(){j--;if(j<0){k=(k-1+its.length)%its.length;j=items(k).length-1}render()}
its.forEach(function(b,i){b.addEventListener("click",function(){open(i)})});
document.getElementById("svx").onclick=close;
document.getElementById("svn").onclick=next;
document.getElementById("svp").onclick=prev;
sv.addEventListener("click",function(e){if(e.target===sv)return close();if(e.target.closest(".svb")&&!e.target.closest("#svh"))next()});
document.addEventListener("keydown",function(e){if(!sv.classList.contains("on"))return;if(e.key==="Escape")close();if(e.key==="ArrowLeft")next();if(e.key==="ArrowRight")prev()});
})();

window.MED7_LOAD=function(i,cb){var A=window.MED7_AUDIO=window.MED7_AUDIO||[];if(A[i-1]){cb(A[i-1]);return}var P=window.MED7_PARTS||{},n=P[i]||1,k=1;(function step(){if(k>n){cb(A[i-1]||null);return}var s=document.createElement("script");s.src="audio"+i+(k===1?"":String.fromCharCode(96+k))+".js";s.onload=function(){k++;step()};s.onerror=function(){cb(null)};document.head.appendChild(s)})()};
(function(){var cs=[].slice.call(document.querySelectorAll(".stories .story"));if(!cs.length)return;var cur=null,curb=null;
function stop(){if(cur){cur.pause();cur=null}if(curb){curb.textContent="\u25B6 \u0627\u0633\u062A\u0645\u0639";curb.classList.remove("on");curb=null}}
function play(b,d){stop();var au=new Audio(d);cur=au;curb=b;b.textContent="\u275A\u275A \u0625\u064A\u0642\u0627\u0641";b.classList.add("on");au.onended=stop;au.play().catch(function(){stop()})}
cs.forEach(function(c){if(!c.hasAttribute("data-au"))return;var i=+c.getAttribute("data-au");if(!i)return;
var w=document.createElement("div");w.className="sw";c.parentNode.insertBefore(w,c);w.appendChild(c);
var b=document.createElement("button");b.type="button";b.className="apl";b.textContent="\u25B6 \u0627\u0633\u062A\u0645\u0639";w.appendChild(b);
b.addEventListener("click",function(){if(curb===b){stop();return}stop();
if(window.MED7_AUDIO&&window.MED7_AUDIO[i-1]){play(b,window.MED7_AUDIO[i-1]);return}
b.textContent="\u23F3";b.classList.add("ld");
window.MED7_LOAD(i,function(d){b.classList.remove("ld");if(!d){b.textContent="\u25B6 \u0627\u0633\u062A\u0645\u0639";return}play(b,d)})})})})();
(function(){var l=document.createElement("link");l.rel="icon";l.type="image/svg+xml";l.href="favicon.svg";document.head.appendChild(l)})();

(function(){document.querySelectorAll(".stories .story .pl").forEach(function(p,i){p.addEventListener("click",function(e){e.preventDefault();e.stopPropagation();var w=p.closest(".sw");var b=w&&w.querySelector(".apl");if(b)b.click()})})})();
(function(){var o=document.getElementById("briefBtn");if(!o)return;var b=o.cloneNode(false);b.textContent="\u0628\u0627\u0644\u0645\u062E\u062A\u0635\u0631";o.parentNode.replaceChild(b,o);var p=document.getElementById("briefp");if(p)p.style.display="none";var st=document.querySelector(".stories");var sec=st&&st.closest("section");if(sec)sec.id="brief";function go(){if(sec){sec.scrollIntoView({behavior:"smooth",block:"start"})}else{location.href="index.html#brief"}}b.addEventListener("click",go);if(sec&&location.hash==="#brief"){setTimeout(function(){sec.scrollIntoView({block:"start"})},400)}})();

(function(){var sb=document.getElementById("srchBtn");if(sb&&!document.querySelector(".ib.lis")){var l=document.createElement("a");l.href="audio.html";l.className="ib lis";l.setAttribute("aria-label","\u0627\u0633\u0645\u0639 \u0627\u0644\u062E\u0628\u0631");l.innerHTML='<svg viewBox="0 0 24 24" fill="currentColor"><path d="M3 9v6h4l5 4V5L7 9H3z"/><path d="M15 8.5a5 5 0 010 7M17.5 6a8.5 8.5 0 010 12" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg><span>\u0627\u0633\u0645\u0639 \u0627\u0644\u062E\u0628\u0631</span>';sb.parentNode.insertBefore(l,sb)}var dp=document.querySelector(".drawer .dp");if(dp&&!dp.querySelector('a[href="audio.html"]')){var v=dp.querySelector('a[href="video.html"]');var d=document.createElement("a");d.href="audio.html";d.textContent="\u0627\u0644\u0623\u062E\u0628\u0627\u0631 \u0627\u0644\u0645\u0633\u0645\u0648\u0639\u0629";if(v)v.parentNode.insertBefore(d,v.nextSibling);else dp.appendChild(d)}})();

(function(){var as=[].slice.call(document.querySelectorAll(".tt a .thl"));if(!as.length)return;
function fit(){var narrow=innerWidth<=700;as.forEach(function(sp){var lh=parseFloat(getComputedStyle(sp).lineHeight)||20,full=sp.dataset.full||sp.textContent;sp.dataset.full=full;
if(!narrow){sp.style.maxHeight="";sp.style.overflow="";sp.style.display="";sp.textContent=full;return}
var mx=Math.ceil(lh*2)+1;sp.style.display="block";sp.style.overflow="hidden";sp.style.maxHeight=Math.ceil(lh*2)+"px";sp.textContent=full;if(sp.scrollHeight<=mx)return;
var lo=0,hi=full.length;while(lo<hi){var mid=Math.ceil((lo+hi)/2);sp.textContent=full.slice(0,mid)+"\u2026";if(sp.scrollHeight<=mx)lo=mid;else hi=mid-1}
sp.textContent=full.slice(0,lo).replace(/[\s\u060C.:]+$/,"")+"\u2026"})}
fit();var t;addEventListener("resize",function(){clearTimeout(t);t=setTimeout(fit,150)})})();
/* favicons */
(function(){var h=document.head;if(!h)return;[['icon','image/png','32x32','/favicon-32.png'],['icon','image/png','512x512','/favicon-512.png'],['apple-touch-icon','','','/favicon-180.png']].forEach(function(c){var l=document.createElement('link');l.rel=c[0];if(c[1])l.type=c[1];if(c[2])l.sizes=c[2];l.href=c[3];h.appendChild(l);});})();
