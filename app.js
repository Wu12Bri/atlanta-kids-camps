(function(){"use strict";
var cfg=window.SITE_CONFIG||{};
function $(i){return document.getElementById(i)}
function esc(s){return String(s==null?"":s).replace(/[&<>"]/g,function(m){return{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[m]})}
document.querySelectorAll("#contact-btn").forEach(function(a){if(cfg.contactEmail){a.href="mailto:"+cfg.contactEmail+"?subject=Featured%20listing"}else{a.removeAttribute("href");a.setAttribute("aria-disabled","true");a.textContent+=" (contact email coming soon)"}});
var fp=$("feat-price");if(fp)fp.textContent=cfg.featuredStartingRate||"Pricing coming January 2027";

/* ---- Next sign-up dates strip: drop items that passed since the last build ---- */
(function(){var t=new Date(),d=t.getFullYear()+"-"+("0"+(t.getMonth()+1)).slice(-2)+"-"+("0"+t.getDate()).slice(-2);[].forEach.call(document.querySelectorAll(".nd-list li[data-date]"),function(li){if(li.getAttribute("data-date")<d)li.remove()});var nl=document.querySelector(".nd-list");if(nl&&!nl.children.length){var sc=nl.closest(".nextdl");if(sc)sc.hidden=true}})();
document.querySelectorAll(".site-nav").forEach(function(nav){nav.addEventListener("click",function(e){var a=e.target.closest&&e.target.closest("a");if(!a)return;var box=nav.querySelector(".nav-check");if(box)box.checked=false;var more=nav.querySelector(".nav-more");if(more)more.open=false})});
/* ---- Sign-up alerts ---- */
var dlg=$("alert-dlg"),af=$("alert-form"),live=!!cfg.signupEndpoint,lastFocus=null;
var LABELS={tennis:"Tennis",farm:"Farm & animals",horse:"Horses",nature:"Nature & outdoors",garden:"Gardening",survival:"Survival skills",trades:"Blacksmithing & maker",art:"Art",theatre:"Theatre",dance:"Dance",swim:"Swim",sports:"Sports",gym:"Gymnastics",stem:"STEM / LEGO / coding",day:"Day camps","break":"School-break",after:"After-school",library:"Library",free:"Free programs",unusual:"Unusual & offbeat",outdoor:"Outdoor & adventure",ninja:"Ninja & parkour",music:"Music & rock band"};
var CAT_MAP={stem:"STEM / LEGO / coding",art:"Arts and theatre",theatre:"Arts and theatre",dance:"Arts and theatre",trades:"Arts and theatre",sports:"Sports and outdoors",tennis:"Sports and outdoors",horse:"Sports and outdoors",swim:"Sports and outdoors",gym:"Sports and outdoors",nature:"Sports and outdoors",farm:"Sports and outdoors",garden:"Sports and outdoors",survival:"Sports and outdoors",unusual:"Sports and outdoors",day:"Day camps",after:"Day camps",library:"Free library and community",free:"Free library and community","break":"School-break camps",outdoor:"Sports and outdoors",ninja:"Sports and outdoors",music:"Arts and theatre"};
var COUNTY={cobb:"Cobb","north-fulton":"North Fulton",atlanta:"Atlanta / DeKalb",metro:"Metro-wide","day-trip":"Day trip / overnight"};
function seasonGuess(c){var t=(c.category+" "+c.dates).toLowerCase(),o=[];if(/spring|break/.test(t))o.push("Spring break");if(/summer|weeks|may|june|july/.test(t))o.push("Summer");if(/fall|winter|break/.test(t))o.push("Fall/Winter break");return o}
function err(id,m){var e=$(id);if(e)e.textContent=m||""}
function openAlert(o){if(!dlg)return;lastFocus=document.activeElement;af.reset();["a-email-err","a-what-err","a-season-err","a-consent-err"].forEach(function(i){err(i)});$("a-msg").textContent="";
$("a-camp").value=o.camp||"";$("a-act").value=o.activity||"";
var ss=o.seasons||[];af.querySelectorAll('input[name=season_opt]').forEach(function(b){b.checked=ss.indexOf(b.value)>-1});
var cats=o.categories||[];if(!cats.length&&o.activity&&CAT_MAP[o.catKey])cats=[CAT_MAP[o.catKey]];if(!cats.length&&o.activity){af.querySelectorAll('input[name=cat_opt]').forEach(function(b){if((o.activity||"").toLowerCase().indexOf(b.value.toLowerCase().split(" / ")[0])>-1)b.checked=true})}
af.querySelectorAll('input[name=cat_opt]').forEach(function(b){if(cats.indexOf(b.value)>-1)b.checked=true});
if(o.area){var sel=$("a-area");for(var i=0;i<sel.options.length;i++){if(sel.options[i].text.toLowerCase().indexOf(o.area.toLowerCase())===0)sel.selectedIndex=i}}
$("alert-title").textContent="Email me when "+(o.camp||o.activity||"camp")+" sign-ups open";
$("alert-soon").hidden=live;$("a-submit").disabled=!live;$("a-submit").textContent=live?"Email me":"Alerts launching soon";
if(dlg.showModal)dlg.showModal();else dlg.setAttribute("open","");$("a-email").focus()}
window.openCampAlert=function(o){openAlert(o||{})};
function closeAlert(){if(dlg.close)dlg.close();else dlg.removeAttribute("open");if(lastFocus&&lastFocus.focus)lastFocus.focus()}
function isAjaxEndpoint(u){return /\/ajax\//.test(u||"")||(cfg.signupMode==="ajax")}
if(dlg){$("alert-close").onclick=closeAlert;$("alert-cancel").onclick=closeAlert;dlg.addEventListener("click",function(e){if(e.target===dlg)closeAlert()});
if(live&&!isAjaxEndpoint(cfg.signupEndpoint)){af.action=cfg.signupEndpoint;af.method="post";af.target="_blank"}
if(live&&cfg.signupHoneypot){var h=document.createElement("input");h.type="text";h.name=cfg.signupHoneypot;h.tabIndex=-1;h.value="";h.setAttribute("aria-hidden","true");h.className="hp";h.autocomplete="off";af.appendChild(h)}
af.addEventListener("submit",function(e){var ok=true,em=$("a-email").value.trim();
if(!/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(em)){err("a-email-err","Enter a valid email address.");ok=false}else err("a-email-err");
var cats=[].map.call(af.querySelectorAll('input[name=cat_opt]:checked'),function(b){return b.value});
if(!$("a-camp").value.trim()&&!$("a-act").value.trim()&&!cats.length){err("a-what-err","Pick a category, or name a camp or activity.");ok=false}else err("a-what-err");
var ss=[].map.call(af.querySelectorAll('input[name=season_opt]:checked'),function(b){return b.value});if(!ss.length){err("a-season-err","Pick at least one season.");ok=false}else err("a-season-err");
if(!$("a-consent").checked){err("a-consent-err","Please agree so we can email you.");ok=false}else err("a-consent-err");
$("a-season").value=ss.join(", ");$("a-activities").value=cats.join(", ");$("a-tags").value=cfg.signupTags||"";if(!cfg.signupTags)$("a-tags").disabled=true;
if(!ok||!live){e.preventDefault();if(ok&&!live)$("a-msg").textContent="Alerts aren’t live yet, so nothing was saved.";return}
if(!isAjaxEndpoint(cfg.signupEndpoint)){$("a-msg").textContent="Opening our email provider in a new tab to confirm your sign-up…";return}
e.preventDefault();
var payload={EMAIL:em,CAMP:$("a-camp").value.trim(),ACTIVITY:$("a-act").value.trim(),ACTIVITIES:cats.join(", "),SEASON:ss.join(", "),AREA:$("a-area").value,_subject:"Camp alert signup — Atlanta Kids Camps",_template:"table",_captcha:"false",_replyto:em};
if(cfg.signupHoneypot)payload[cfg.signupHoneypot]="";
$("a-submit").disabled=true;$("a-msg").textContent="Saving your alert…";
function mailtoFallback(){var body=["EMAIL: "+em,"CAMP: "+payload.CAMP,"ACTIVITY: "+payload.ACTIVITY,"ACTIVITIES: "+payload.ACTIVITIES,"SEASON: "+payload.SEASON,"AREA: "+payload.AREA,"Consent: yes"].join("\n");var href="mailto:signup@atlantakidscamps.com?subject="+encodeURIComponent("Camp alert signup — Atlanta Kids Camps")+"&body="+encodeURIComponent(body);$("a-msg").textContent="Our web form relay is busy — opening your email app to finish. Or email signup@atlantakidscamps.com.";window.location.href=href;$("a-submit").disabled=false}
fetch(cfg.signupEndpoint,{method:"POST",headers:{"Content-Type":"application/json","Accept":"application/json"},body:JSON.stringify(payload)})
.then(function(r){return r.text().then(function(txt){var j=null;try{j=JSON.parse(txt)}catch(e){};return {ok:r.ok,j:j,txt:txt}})}).then(function(x){
  if(x.j&&x.j.existing){$("a-msg").innerHTML='This email is already on our alert list, so we didn’t change anything. To add this camp or change what we send, <a href="/account/">sign in to My camp calendar</a> (we’ll email you a link) or use the link in any alert email.';$("a-submit").disabled=false;return}
  if(x.ok||(x.j&&(x.j.success==="true"||x.j.success===true))){try{if(window.mogulStats)window.mogulStats.track("signup")}catch(_e){}$("a-msg").textContent="You’re on the list. We’ll email you when matching sign-ups open. Use the link in any alert email to change preferences or unsubscribe.";setTimeout(closeAlert,1600)}
  else{mailtoFallback()}
}).catch(function(){mailtoFallback()})})}
document.addEventListener("click",function(e){var b=e.target.closest&&e.target.closest(".alert-open");if(!b)return;e.preventDefault();
var catKey=b.getAttribute("data-cat")||"";openAlert({camp:b.getAttribute("data-camp")||"",activity:b.getAttribute("data-activity")||"",seasons:(b.getAttribute("data-seasons")||"").split("|").filter(Boolean),area:b.getAttribute("data-area")||"",catKey:catKey,categories:catKey&&CAT_MAP[catKey]?[CAT_MAP[catKey]]:[]})});
var aff=$("aff-slot");if(aff&&cfg.activityHeroAffiliateUrl){aff.innerHTML='<p class="aff">Looking for more options? <a rel="sponsored noopener" target="_blank" href="'+esc(cfg.activityHeroAffiliateUrl)+'">Browse more Atlanta camps on ActivityHero</a> <span class="badge">affiliate</span></p>'}
/* ☆ Save to My camp calendar (optional account). Signed in: saves through the signup Worker. Signed out: remembers the camp and opens /account/ to sign in. */
var AKC_SK="akc_session",AKC_NK="akc_saved_names",AKC_PK="akc_pending_saves";
function akcGet(k){try{return localStorage.getItem(k)}catch(e){return null}}function akcSet(k,v){try{v===null?localStorage.removeItem(k):localStorage.setItem(k,v)}catch(e){}}
function akcSaved(){try{return JSON.parse(akcGet(AKC_NK)||"[]")}catch(e){return []}}
function akcSavedSlugs(){try{return JSON.parse(akcGet("akc_saved_slugs")||"[]")}catch(e){return []}}
function clipDates(s){s=String(s||"").replace(/\s+/g," ").trim();if(s.length<=300)return s;var t=s.slice(0,299),i=t.lastIndexOf(" ");if(i>200)t=t.slice(0,i);return t.replace(/[ ,;:—-]+$/,"")+"…"}
function saveHref(slug,name,dates){var q="save="+encodeURIComponent(slug||"");if(name)q+="&name="+encodeURIComponent(name);dates=clipDates(dates);if(dates)q+="&dates="+encodeURIComponent(dates);return "/calendar?"+q}
function akcMark(){var names=akcSaved(),slugs=akcSavedSlugs();[].forEach.call(document.querySelectorAll(".save-camp"),function(b){var on=slugs.indexOf(b.getAttribute("data-slug"))>-1||names.indexOf(b.getAttribute("data-camp"))>-1;b.classList.toggle("saved",on);b.textContent=on?"★ Saved":"☆ Save";b.setAttribute("aria-pressed",on?"true":"false")})}
window.akcMark=akcMark;
function rememberSaved(slug,name){var slugs=akcSavedSlugs(),names=akcSaved();if(slug&&slugs.indexOf(slug)<0)slugs.push(slug);if(name&&names.indexOf(name)<0)names.push(name);akcSet("akc_saved_slugs",JSON.stringify(slugs));akcSet(AKC_NK,JSON.stringify(names))}
function savePayload(b){var slug=b.getAttribute("data-slug")||"",name=b.getAttribute("data-camp")||"",dates=clipDates(b.getAttribute("data-dates")||"");return {camp:slug,name:name,dates:dates}}
document.addEventListener("click",function(e){var b=e.target.closest&&e.target.closest(".save-camp");if(!b)return;e.preventDefault();
  var item=savePayload(b),href=b.getAttribute("href")||saveHref(item.camp,item.name,item.dates);
  if(b.classList.contains("saved")){location.href="/calendar";return}
  b.setAttribute("aria-busy","true");b.textContent="Saving…";
  fetch("/api/saved",{method:"POST",credentials:"same-origin",headers:{"Content-Type":"application/json","Accept":"application/json"},body:JSON.stringify(item)})
    .then(function(r){return r.json().catch(function(){return{}}).then(function(j){j._s=r.status;return j})})
    .then(function(j){b.removeAttribute("aria-busy");
      if(j._s===401||j._s===403){location.href=href;return}
      if(j._s>=200&&j._s<300){rememberSaved(item.camp,item.name);try{if(window.mogulStats)window.mogulStats.track("save_camp")}catch(_e){}akcMark();return}
      location.href=href})
    .catch(function(){b.removeAttribute("aria-busy");location.href=href})});
akcMark();
fetch("/api/saved",{credentials:"same-origin",headers:{"Accept":"application/json"}}).then(function(r){return r.ok?r.json():null}).then(function(j){if(!j)return;var rows=Array.isArray(j)?j:(j.saved||j.camps||j.items||[]);if(!Array.isArray(rows))return;var slugs=[],names=[];rows.forEach(function(c){if(!c)return;if(typeof c==="string"){names.push(c);return}if(c.camp)slugs.push(c.camp);if(c.slug)slugs.push(c.slug);if(c.name)names.push(c.name)});akcSet("akc_saved_slugs",JSON.stringify(slugs));akcSet(AKC_NK,JSON.stringify(names));akcMark()}).catch(function(){});
function campBySlug(slug){if(!slug||!window.CAMPS)return null;for(var i=0;i<window.CAMPS.length;i++){if(window.CAMPS[i].slug===slug)return window.CAMPS[i]}return null}
function slugFromNode(el){if(!el)return "";if(el.getAttribute&&el.getAttribute("data-slug"))return el.getAttribute("data-slug");var a=el.querySelector&&el.querySelector('a[href*="/camps/"]');if(!a)return "";var m=(a.getAttribute("href")||"").match(/\/camps\/([^\/]+)/);return m?m[1]:""}
function seasonsOf(c){return c.seasons||[]}
function seasonOk(c,v){if(!v||v==="all")return true;return seasonsOf(c).indexOf(v)>-1}
function openOk(c,on){return !on||!!c.open_2027}
function careOk(c,on){return !on||!!c.extended_care}
function syncCmpTable(keep, order){var tb=document.querySelector("table.cmp tbody");if(!tb)return;var rows=[].slice.call(tb.querySelectorAll("tr")), map={}, vis=0;rows.forEach(function(tr){var sl=slugFromNode(tr);map[sl]=tr;var on=!keep||keep[sl];tr.hidden=!on;if(on)vis++});if(order&&order.length){order.forEach(function(sl){if(map[sl])tb.appendChild(map[sl])})}var empty=document.getElementById("hub-empty");if(empty&&document.getElementById("hub-filters"))empty.hidden=vis>0}
(function(){var form=$("hub-filters");if(!form||!window.CAMPS)return;
var q=$("hub-q"),age=$("hub-age"),sort=$("hub-sort"),low=$("hub-low"),open=$("hub-open"),care=$("hub-care"),typ=$("hub-type"),cat=$("hub-cat");
var cards=[].slice.call(document.querySelectorAll("article.card[data-slug], .lp-grid article.card, .grid article.card"));
if(!cards.length)cards=[].slice.call(document.querySelectorAll("article.card"));
cards.forEach(function(card,i){if(!card.getAttribute("data-slug"))card.setAttribute("data-slug",slugFromNode(card));card.setAttribute("data-ord",String(i))});
var pageCount=cards.length;
function ageVal(){return !age||age.value===""?null:+age.value}
function textOf(c,card){return [c.name,c.provider,c.area,c.category,c.ages,c.price_week,c.dates,c.registration,card.textContent].join(" ").toLowerCase()}
function match(card){var c=campBySlug(card.getAttribute("data-slug"));if(!c)return true;var t=(q&&q.value||"").trim().toLowerCase(),a=ageVal();
if(t&&textOf(c,card).indexOf(t)<0)return false;
if(typ&&typ.value!=="all"&&(c.type||"camp")!==typ.value)return false;
if(cat&&cat.value!=="all"){var tags=c.interests||[];if(cat.value==="free"){if(!(c.price_low===0||tags.indexOf("free")>-1))return false}else if(tags.indexOf(cat.value)<0)return false}
if(a!==null){if(c.age_min==null||c.age_max==null||a<c.age_min||a>c.age_max)return false}
if(low&&low.checked&&!(c.free_low_cost||c.price_low===0))return false;
if(open&&open.checked&&!c.open_2027)return false;
if(care&&care.checked&&!c.extended_care)return false;
return true}
function apply(){var vis=[], keep={};cards.forEach(function(card){var on=match(card);card.hidden=!on;if(on){vis.push(card);keep[card.getAttribute("data-slug")]=1}});
var mode=sort?sort.value:"page";vis.sort(function(x,y){if(mode==="name"){var a=campBySlug(x.getAttribute("data-slug")),b=campBySlug(y.getAttribute("data-slug"));return ((a&&a.name)||"").localeCompare((b&&b.name)||"")}if(mode==="price"){var a=campBySlug(x.getAttribute("data-slug")),b=campBySlug(y.getAttribute("data-slug"));var p=a&&a.price_low!=null?a.price_low:1e9,r=b&&b.price_low!=null?b.price_low:1e9;if(p!==r)return p-r;return ((a&&a.name)||"").localeCompare((b&&b.name)||"")}return (+x.getAttribute("data-ord"))-(+y.getAttribute("data-ord"))});
var grids=[].slice.call(document.querySelectorAll(".lp-grid, .grid"));vis.forEach(function(card){var g=card.parentNode;if(g)g.appendChild(card)});
var count=$("hub-count");if(count)count.textContent=vis.length+" of "+pageCount+" programs";
syncCmpTable(keep, vis.map(function(card){return card.getAttribute("data-slug")}));
var empty=$("hub-empty");if(empty)empty.hidden=vis.length>0}
function reset(){if(q)q.value="";if(age)age.value="";if(sort)sort.value="page";if(low)low.checked=false;if(open)open.checked=false;if(care)care.checked=false;if(typ)typ.value="all";if(cat)cat.value="all";apply()}
if(q)q.addEventListener("input",apply);[age,sort,low,open,care,typ,cat].forEach(function(el){if(el)el.addEventListener("change",apply)});
if($("hub-reset"))$("hub-reset").onclick=reset;if($("hub-reset2"))$("hub-reset2").onclick=reset;apply()})();
var grid=$("grid");if(!grid||!window.CAMPS)return;if(window.MutationObserver)new MutationObserver(akcMark).observe(grid,{childList:true});
var q=$("q"),cat=$("cat"),age=$("age"),sort=$("sort"),low=$("low"),area=$("area"),typ=$("type"),season=$("season"),openF=$("open"),careF=$("care");
var sec=document.getElementById("camps"),county=sec?(sec.getAttribute("data-county")||""):"",kind=sec?(sec.getAttribute("data-kind")||""):"";
var camps=(county?window.CAMPS.filter(function(c){return c.county===county||c.county==="metro"}):window.CAMPS).filter(function(c){return (!kind||(c.type||"camp")===kind)&&!c.hide_from_browse});
function tagsOf(c){return c.interests||[]}
function agesLabel(c){var a=String(c.ages==null?"":c.ages).trim();if(!a)return "Ages: see site";if(/^ages?\b/i.test(a))return a.charAt(0).toUpperCase()+a.slice(1);return /^[0-9<]/.test(a)?"Ages "+a:a.charAt(0).toUpperCase()+a.slice(1)}
function campUrl(c){return c.slug?"/camps/"+c.slug+"/":c.source_url}
function firstWeek(c){var today=isoToday(),best="",i,sess=c.sessions||[];for(i=0;i<sess.length;i++){if(sess[i].start&&sess[i].end&&sess[i].end>=today&&(!best||sess[i].start<best))best=sess[i].start}return best}
function inviteHref(c){var w=firstWeek(c);return "/invite/new?camp="+encodeURIComponent(c.slug||"")+(w?"&week="+encodeURIComponent(w):"")}
function datesAttr(c){return esc(clipDates(c.save_dates||c.dates||""))}
function flagHtml(c){var f=c.status_flag;if(!f)return "";var past=(f.indexOf("2026")>-1&&f.indexOf("2027")<0)||/^last season/i.test(f);return '<p class="flag'+(past?' past':'')+'">'+esc(f)+'</p>'}
function typeOf(c){return c.type||"camp"}
function interestOk(c,v){if(!v||v==="all")return true;var t=tagsOf(c);if(v==="free")return c.price_low===0||t.indexOf("free")>-1;return t.indexOf(v)>-1}
function typeOk(c,v){if(!v||v==="all")return true;return typeOf(c)===v}
function ageOk(c,a){if(a===null)return true;if(c.age_min==null||c.age_max==null)return false;return a>=c.age_min&&a<=c.age_max}
function areaOk(c,v){return !v||v==="all"||c.county===v||c.county==="metro"}
function ageVal(){return age.value===""?null:+age.value}
function setSel(el,v){if(!el||v==null)return;for(var i=0;i<el.options.length;i++){if(el.options[i].value===v){el.value=v;return}}}
try{var P=new URLSearchParams(location.search);if(P.get("q"))q.value=P.get("q");setSel(cat,P.get("interest"));setSel(age,P.get("age"));setSel(area,P.get("area"));setSel(typ,P.get("type"));setSel(season,P.get("season"));if(P.get("free")==="1")low.checked=true;if(openF&&P.get("open")==="1")openF.checked=true;if(careF&&P.get("care")==="1")careF.checked=true;setSel(sort,P.get("sort"))}catch(e){}
function isoToday(){var t=new Date();return t.getFullYear()+"-"+("0"+(t.getMonth()+1)).slice(-2)+"-"+("0"+t.getDate()).slice(-2)}
function soonKey(c){var today=isoToday(),best="",i,regs=c.reg_dates||[],sess=c.sessions||[];
  for(i=0;i<regs.length;i++){if(regs[i].date&&regs[i].date>=today&&(!best||regs[i].date<best))best=regs[i].date}
  if(best)return [0,best,c.name];
  best="";for(i=0;i<sess.length;i++){if(sess[i].start&&(!best||sess[i].start<best))best=sess[i].start}
  if(best)return [1,best,c.name];return [2,"",c.name]}
function cmpSoon(x,y){var a=soonKey(x),b=soonKey(y);if(a[0]!==b[0])return a[0]-b[0];if(a[1]!==b[1])return a[1]<b[1]?-1:1;return a[2].localeCompare(b[2])}
function syncUrl(){try{var P=new URLSearchParams(location.search);["q","interest","age","area","type","free","sort","open","care","season"].forEach(function(k){P.delete(k)});var t=q.value.trim();if(t)P.set("q",t);if(cat.value!=="all")P.set("interest",cat.value);if(age.value!=="")P.set("age",age.value);if(area&&area.value!=="all")P.set("area",area.value);if(typ&&typ.value!=="all")P.set("type",typ.value);if(low.checked)P.set("free","1");if(openF&&openF.checked)P.set("open","1");if(careF&&careF.checked)P.set("care","1");if(season&&season.value!=="all")P.set("season",season.value);if(sort.value!=="soon")P.set("sort",sort.value);var s=P.toString();history.replaceState(null,"",location.pathname+(s?"?"+s:"")+location.hash)}catch(e){}}
function render(){var t=q.value.trim().toLowerCase(),a=ageVal(),av=area?area.value:"all";
var l=camps.filter(function(c){return interestOk(c,cat.value)&&typeOk(c,typ?typ.value:"all")&&areaOk(c,av)&&(!low.checked||c.free_low_cost||c.price_low===0)&&ageOk(c,a)&&seasonOk(c,season?season.value:"all")&&openOk(c,openF&&openF.checked)&&careOk(c,careF&&careF.checked)&&(!t||[c.name,c.provider,c.area,c.category,c.ages,c.price_week,c.dates,typeOf(c),tagsOf(c).map(function(k){return LABELS[k]||k}).join(" ")].join(" ").toLowerCase().indexOf(t)>-1)});
l.sort(function(x,y){if(sort.value==="price"){var p=x.price_low==null?1e9:x.price_low,r=y.price_low==null?1e9:y.price_low;if(p!==r)return p-r;return x.name.localeCompare(y.name)}if(sort.value==="name")return x.name.localeCompare(y.name);return cmpSoon(x,y)});
$("count").textContent=l.length+" of "+camps.length+" programs";
grid.innerHTML=l.length?l.map(function(c){var tg=tagsOf(c).filter(function(k){return k!=="free"&&k!=="unusual"}).slice(0,4);return '<article class="card" data-slug="'+esc(c.slug||"")+'"><div class="badges"><span class="badge price">'+esc(c.price_low==null?"Price: see site":c.price_low===0?"Free":"From $"+c.price_low)+'</span><span class="badge age">'+esc(agesLabel(c))+'</span>'+(typeOf(c)==="class"?'<span class="badge kind">Class</span>':'')+(c.free_low_cost?'<span class="badge ok">Free/low-cost/aid</span>':'')+(tagsOf(c).indexOf("unusual")>-1?'<span class="badge odd">Unusual</span>':'')+(c.no_dates_badge?'<span class="badge nodates">No dates available at this time — check back</span>':'')+'</div><h3><a href="'+esc(campUrl(c))+'">'+esc(c.name)+'</a></h3><p class="meta">'+esc(c.category)+' · '+esc(c.area)+(COUNTY[c.county]&&!county?' · <strong>'+esc(COUNTY[c.county])+'</strong>':'')+'</p>'+(tg.length?'<p class="tags">'+tg.map(function(k){return '<span class="tag">'+esc(LABELS[k]||k)+'</span>'}).join("")+'</p>':'')+flagHtml(c)+'<dl><dt>Price</dt><dd>'+esc(c.price_week)+(c.price_note?' <span class="small">'+esc(c.price_note)+'</span>':'')+'</dd><dt>Dates</dt><dd>'+esc(c.browse_dates||c.dates)+'</dd><dt>Sign-up</dt><dd>'+esc(c.registration)+'</dd></dl><p class="src"><a href="'+esc(campUrl(c))+'">Full details</a> · <a href="'+esc(c.source_url)+'" target="_blank" rel="noopener">Provider page ↗</a> <span class="small">checked '+esc(c.last_checked)+'</span></p><div class="card-actions"><button type="button" class="btn sm add-cal" data-slug="'+esc(c.slug||"")+'" data-camp="'+esc(c.name)+'">Add to your calendar</button><button type="button" class="btn ghost sm alert-open" data-camp="'+esc(c.name)+'" data-activity="'+esc(c.category)+'" data-cat="'+esc(tagsOf(c)[0]||"")+'" data-seasons="'+esc(seasonGuess(c).join("|"))+'" data-area="'+esc(COUNTY[c.county]&&c.county!=="metro"?COUNTY[c.county]:"")+'">🔔 Email me when sign-ups open</button><a class="btn ghost sm save-camp" href="'+esc(saveHref(c.slug,c.name,c.save_dates||c.dates))+'" data-camp="'+esc(c.name)+'" data-slug="'+esc(c.slug||"")+'" data-dates="'+datesAttr(c)+'" aria-label="Save '+esc(c.name)+' to my camp calendar">☆ Save</a><a class="btn ghost sm invite-camp" href="'+esc(inviteHref(c))+'">Invite friends</a></div><p class="small dates-note">Dates subject to change — check with the camp.</p></article>'}).join(""):'<p class="empty">No programs match. <button type="button" class="btn ghost" id="reset2">Clear filters</button></p>';
var r2=$("reset2");if(r2)r2.onclick=reset;
var aa=$("act-alert");if(aa){if(cat.value!=="all"&&LABELS[cat.value]){var lab=LABELS[cat.value];aa.hidden=false;aa.innerHTML='<p><strong>Want '+esc(lab)+' alerts?</strong> Get one email when '+esc(lab.toLowerCase())+' sign-ups open'+(l.length?'':' (we’ll add listings as camps announce)')+'.</p><button type="button" class="btn sm alert-open" data-activity="'+esc(lab)+'" data-cat="'+esc(cat.value)+'" data-area="'+esc(COUNTY[county]||"")+'">🔔 Email me when '+esc(lab)+' sign-ups open</button>'}else{aa.hidden=true;aa.innerHTML=""}}
document.querySelectorAll(".chip").forEach(function(ch){ch.setAttribute("aria-pressed",ch.getAttribute("data-cat")===cat.value?"true":"false")});
var keep={};l.forEach(function(c){if(c.slug)keep[c.slug]=1});syncCmpTable(keep,l.map(function(c){return c.slug}))}
function update(){render();syncUrl()}
function reset(){q.value="";cat.value="all";age.value="";if(area)area.value="all";if(typ)typ.value="all";if(season)season.value="all";sort.value="soon";low.checked=false;if(openF)openF.checked=false;if(careF)careF.checked=false;update()}
q.addEventListener("input",update);[cat,age,sort,low,area,typ,season,openF,careF].forEach(function(e){if(e)e.addEventListener("change",update)});$("reset").onclick=reset;document.querySelectorAll(".chip").forEach(function(ch){ch.onclick=function(){cat.value=ch.getAttribute("data-cat")===cat.value?"all":ch.getAttribute("data-cat");update()}});
document.querySelectorAll("a[data-interest]").forEach(function(a){a.addEventListener("click",function(ev){ev.preventDefault();cat.value=a.getAttribute("data-interest");update();if(sec&&sec.scrollIntoView)sec.scrollIntoView({behavior:"smooth"})})});
(function(){var bar=$("find-bar"),fa=$("find-age"),fs=$("find-season"),fr=$("find-area");if(!bar)return;
function pull(){if(fa&&age)fa.value=age.value;if(fs&&season)fs.value=season.value;if(fr&&area)fr.value=area.value}
function push(go){if(fa&&age)age.value=fa.value;if(fs&&season)season.value=fs.value;if(fr&&area)area.value=fr.value;update();if(go&&sec&&sec.scrollIntoView)sec.scrollIntoView({behavior:"smooth"})}
pull();bar.addEventListener("submit",function(ev){ev.preventDefault();push(true)});
[fa,fs,fr].forEach(function(el){if(el)el.addEventListener("change",function(){push(false)})});
[age,season,area].forEach(function(el){if(el)el.addEventListener("change",pull)});
if($("reset")){var oldReset=$("reset").onclick;$("reset").onclick=function(){if(oldReset)oldReset();pull()}}
})();
render()})();
