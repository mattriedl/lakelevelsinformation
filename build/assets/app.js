(function(){
var $=function(s,e){return(e||document).querySelector(s)},$$=function(s,e){return[].slice.call((e||document).querySelectorAll(s))};
var esc=function(s){return String(s).replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})};
var idx=null;function index(){return idx||(idx=fetch('/lakes.json?v='+(document.documentElement.dataset.v||'')).then(function(r){return r.json()}))}
/* row: 0 slug, 1 name, 2 states, 3 level, 4 vs average, 5 7-day change, 6 map x, 7 map y, 8 date, 9 searches */
/* search */
$$('.find').forEach(function(f){var i=$('input',f),u=$('.hits',f),on=-1;
 function draw(){var q=i.value.toLowerCase().replace(/[^a-z0-9 ]/g,'').trim();if(q.length<2){u.innerHTML='';return}
  index().then(function(L){var w=q.split(' ').filter(function(x){return x!='lake'&&x!='level'&&x!='levels'&&x!='reservoir'});if(!w.length)w=[q];
   var r=L.filter(function(l){var t=(l[1]+' '+l[2]).toLowerCase().replace(/[^a-z0-9 ]/g,'');return w.every(function(x){return t.indexOf(x)>=0})}).sort(function(a,b){var s=function(l){return(l[1].toLowerCase().replace(/^lake /,'').indexOf(w[0])==0?1e6:0)+l[9]};return s(b)-s(a)}).slice(0,8);
   on=-1;u.innerHTML=r.length?r.map(function(l){return'<li><a href="/lakes/'+l[0]+'/">'+esc(l[1])+' <small>'+esc(l[2])+', '+l[3].toLocaleString('en-US')+' ft</small></a></li>'}).join(''):'<li><a href="/lakes/">No match. See all lakes A to Z</a></li>'})}
 i.addEventListener('input',draw);i.addEventListener('keydown',function(e){var a=$$('a',u);if(e.key=='ArrowDown'||e.key=='ArrowUp'){e.preventDefault();on=Math.max(0,Math.min(a.length-1,on+(e.key=='ArrowDown'?1:-1)));a.forEach(function(x,k){x.classList.toggle('on',k==on)})}else if(e.key=='Enter'){e.preventDefault();(a[on]||a[0]||{click:draw}).click()}else if(e.key=='Escape')u.innerHTML=''});
 document.addEventListener('click',function(e){if(!f.contains(e.target))u.innerHTML=''})});
/* saved lakes (this browser only) */
function saved(){try{return JSON.parse(localStorage.getItem('lakes')||'[]')}catch(e){return[]}}
function store(a){try{localStorage.setItem('lakes',JSON.stringify(a));return true}catch(e){return false}}
var b=$('#save');if(b){var s=b.dataset.slug,paint=function(){var y=saved().indexOf(s)>=0;b.setAttribute('aria-pressed',y);b.textContent=y?'Saved to your lakes':'Save this lake'};paint();b.addEventListener('click',function(){var a=saved(),k=a.indexOf(s);if(k<0)a.push(s);else a.splice(k,1);if(!store(a))b.textContent='Your browser blocks saving';else paint()})}
var m=$('#mine');if(m){var a=saved();if(a.length)index().then(function(L){var r=a.map(function(s){return L.filter(function(l){return l[0]==s})[0]}).filter(Boolean);if(!r.length)return;m.hidden=false;
 $('ul',m).innerHTML=r.map(function(l){var c=l[5];return'<li><a href="/lakes/'+l[0]+'/">'+esc(l[1])+'</a><strong>'+l[3].toLocaleString('en-US',{minimumFractionDigits:2})+' ft</strong>'+(c==null?'':c==0?'No change in a week':(c>0?'Up ':'Down ')+Math.abs(c).toFixed(2)+' ft in a week')+'</li>'}).join('')})}
/* national and state maps */
$$('svg.map[data-dots]').forEach(function(g){index().then(function(L){var ns='http://www.w3.org/2000/svg';L.slice().sort(function(a,b){return a[9]-b[9]}).forEach(function(l){if(l[6]==null)return;var c=document.createElementNS(ns,'circle'),v=l[4];c.setAttribute('cx',l[6]);c.setAttribute('cy',l[7]);c.setAttribute('r',l[9]>=2000?5:3.6);c.setAttribute('fill',v==null?'#7d959c':v<=-2?'#d1451f':v>=2?'#0b3c49':'#1f9bb5');
 var t=document.createElementNS(ns,'title');t.textContent=l[1]+', '+l[2]+': '+l[3].toLocaleString('en-US')+' ft'+(v==null?'':', '+Math.abs(v).toFixed(1)+' ft '+(v<0?'below':'above')+' average for the date');c.appendChild(t);c.addEventListener('click',function(){location.href='/lakes/'+l[0]+'/'});g.appendChild(c)})})});
/* chart read-out */
$$('.chart[data-c]').forEach(function(c){var d=JSON.parse(c.dataset.c),t=document.createElement('div'),v=$('svg',c),ln=$('.cur',c);t.className='tip';c.appendChild(t);
 function mv(e){var r=v.getBoundingClientRect(),x=((e.touches?e.touches[0]:e).clientX-r.left)/r.width*d.w,i=Math.round((x-d.l)/(d.w-d.l-d.r)*(d.v.length-1));i=Math.max(0,Math.min(d.v.length-1,i));var y=d.v[i],D=new Date(Date.UTC(d.s[0],d.s[1]-1,d.s[2]+i)),X=d.l+i/(d.v.length-1)*(d.w-d.l-d.r);
  ln.setAttribute('x1',X);ln.setAttribute('x2',X);ln.style.display='';t.style.display='block';t.innerHTML='<b>'+D.toLocaleDateString('en-US',{month:'short',day:'numeric',year:'numeric',timeZone:'UTC'})+'</b><br>'+(y==null?'No reading':y.toLocaleString('en-US',{minimumFractionDigits:2})+' ft')+(d.a&&d.a[i]!=null?'<br>Average '+d.a[i].toLocaleString('en-US',{minimumFractionDigits:1})+' ft':'');
  var p=X/d.w*r.width;t.style.left=Math.max(0,Math.min(r.width-t.offsetWidth,p-t.offsetWidth/2))+'px'}
 v.addEventListener('mousemove',mv);v.addEventListener('touchstart',mv,{passive:true});v.addEventListener('touchmove',mv,{passive:true});c.addEventListener('mouseleave',function(){t.style.display='none';ln.style.display='none'})});
/* sortable tables */
$$('table.sort').forEach(function(t){$$('thead th',t).forEach(function(h,k){var x=document.createElement('button');x.type='button';while(h.firstChild)x.appendChild(h.firstChild);h.appendChild(x);x.addEventListener('click',function(){var up=h.getAttribute('aria-sort')!='ascending';$$('th[aria-sort]',t).forEach(function(o){o.removeAttribute('aria-sort')});h.setAttribute('aria-sort',up?'ascending':'descending');
 var B=t.tBodies[0],val=function(r){var c=r.cells[k],n=c.dataset.v;return n===''?null:n!=null?parseFloat(n):c.textContent.trim().toLowerCase()};[].slice.call(B.rows).sort(function(a,b){var p=val(a),q=val(b);if(p===null)return 1;if(q===null)return-1;return(p<q?-1:p>q?1:0)*(up?1:-1)}).forEach(function(r){B.appendChild(r)})})})});
/* old reading */
$$('[data-day]').forEach(function(e){var a=Math.floor((Date.now()-new Date(e.dataset.day+'T12:00:00Z'))/864e5);if(a>4)e.hidden=false,e.textContent='This reading is '+a+' days old. The official gauge may have stopped reporting. Check the source linked under the chart.'});
/* weather, sun and moon */
var P=$('#wx');if(P){var la=+P.dataset.lat,lo=+P.dataset.lon,rad=Math.PI/180;
 fetch('https://api.weather.gov/points/'+la.toFixed(4)+','+lo.toFixed(4)).then(function(r){if(!r.ok)throw 0;return r.json()}).then(function(j){return fetch(j.properties.forecast)}).then(function(r){if(!r.ok)throw 0;return r.json()}).then(function(j){
  $('ul',P).innerHTML=j.properties.periods.slice(0,8).map(function(p){return'<li><b>'+esc(p.name)+'</b><strong>'+p.temperature+'°F</strong><br>'+esc(p.shortForecast)+'<br>Wind '+esc(p.windSpeed)+' '+esc(p.windDirection)+(p.probabilityOfPrecipitation&&p.probabilityOfPrecipitation.value?'<br>'+p.probabilityOfPrecipitation.value+'% chance of rain or snow':'')+'</li>'}).join('')}).catch(function(){$('.wm',P).textContent='The forecast did not load. Use the National Weather Service link below.'});
 var tz=P.dataset.tz,J=function(d){return d/864e5-.5+2440588-2451545},ob=rad*23.4397;
 function sunC(d){var M=rad*(357.5291+.98560028*d),L=M+rad*(1.9148*Math.sin(M)+.02*Math.sin(2*M)+.0003*Math.sin(3*M))+rad*102.9372+Math.PI;return{d:Math.asin(Math.sin(ob)*Math.sin(L)),r:Math.atan2(Math.sin(L)*Math.cos(ob),Math.cos(L))}}
 function moonC(d){var L=rad*(218.316+13.176396*d),M=rad*(134.963+13.064993*d),F=rad*(93.272+13.22935*d),l=L+rad*6.289*Math.sin(M),b=rad*5.128*Math.sin(F);return{r:Math.atan2(Math.sin(l)*Math.cos(ob)-Math.tan(b)*Math.sin(ob),Math.cos(l)),d:Math.asin(Math.sin(b)*Math.cos(ob)+Math.cos(b)*Math.sin(ob)*Math.sin(l))}}
 function alt(t,f){var d=J(t),c=f(d),H=rad*(280.16+360.9856235*d)+rad*lo-c.r,p=rad*la;return Math.asin(Math.sin(p)*Math.sin(c.d)+Math.cos(p)*Math.cos(c.d)*Math.cos(H))/rad}
 var fmt=function(t){return new Date(t).toLocaleTimeString('en-US',{hour:'numeric',minute:'2-digit',timeZone:tz})},parts=new Intl.DateTimeFormat('en-US',{timeZone:tz,hour:'numeric',minute:'numeric',second:'numeric',hour12:false}).formatToParts(new Date()).reduce(function(o,p){o[p.type]=+p.value;return o},{}),t0=Date.now()-((parts.hour%24)*3600+parts.minute*60+parts.second)*1000;
 function cross(f,h){var o={},pv=alt(t0,f)-h;for(var i=5;i<=1440;i+=5){var t=t0+i*6e4,a=alt(t,f)-h;if(pv<0&&a>=0&&!o.up)o.up=t-3e5*a/(a-pv);if(pv>=0&&a<0&&!o.dn)o.dn=t-3e5*a/(a-pv);pv=a}return o}
 function peaks(f){var o=[],a=alt(t0-6e5,f),c=alt(t0,f);for(var i=5;i<=1440;i+=5){var n=alt(t0+i*6e4,f);if((c>a&&c>=n)||(c<a&&c<=n))o.push(t0+(i-5)*6e4);a=c;c=n}return o}
 var S=cross(sunC,-.833),M=cross(moonC,.133),d=J(Date.now()),s=sunC(d),q=moonC(d),phi=Math.acos(Math.sin(s.d)*Math.sin(q.d)+Math.cos(s.d)*Math.cos(q.d)*Math.cos(s.r-q.r)),lit=Math.round((1-Math.cos(phi))/2*100),Q=moonC(d+.5),R=sunC(d+.5),ph2=Math.acos(Math.sin(R.d)*Math.sin(Q.d)+Math.cos(R.d)*Math.cos(Q.d)*Math.cos(R.r-Q.r)),wax=ph2>phi,
 nm=lit<3?'New moon':lit>97?'Full moon':lit>=45&&lit<=55?(wax?'First quarter':'Last quarter'):(wax?'Waxing ':'Waning ')+(lit<50?'crescent':'gibbous');
 var span=function(t,h){return fmt(t-h*36e5)+' to '+fmt(t+h*36e5)},maj=peaks(moonC).map(function(t){return span(t,1)}),mn=[M.up,M.dn].filter(Boolean).sort().map(function(t){return span(t,.5)});
 var set=function(k,v){$$('[data-sky="'+k+'"]').forEach(function(e){e.textContent=v})};set('rise',S.up?fmt(S.up):'None today');set('set',S.dn?fmt(S.dn):'None today');set('moon',nm+', '+lit+'% lit');set('major',maj.join(' and ')||'None today');set('minor',mn.join(' and ')||'None today')}
})();
