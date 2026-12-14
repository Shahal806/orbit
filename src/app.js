const $=id=>document.getElementById(id)
function options(id,list){$(id).replaceChildren(...list.map(v=>new Option(v,v)))}
const tabs=[...document.querySelectorAll('nav button')]
const names=['cal','math','math','units','clock','custom','markets','notes']
tabs.forEach((b,i)=>b.onclick=()=>{
 tabs.forEach(t=>t.classList.toggle('on',t===b))
 names.forEach(n=>$(n).hidden=n!==names[i])
 if(i===1||i===2) keypad(i===2)
 $('status').textContent=['Gregorian calendar','Standard','Scientific','Conversion','24-hour clock','Local library','Personal data','Local notes'][i]
})
tabs[0].click()
function download(name,data){
 const a=document.createElement('a')
 a.href=URL.createObjectURL(new Blob([data],{type:'application/octet-stream'}))
 a.download=name
 a.click()
 setTimeout(()=>URL.revokeObjectURL(a.href),5000)
}
const months='January February March April May June July August September October November December'.split(' ')
options('month',months)
let year=new Date().getFullYear(),month=new Date().getMonth(),day=new Date().getDate()
function draw(){
 const angle=i=>'transform="rotate('+i*6+')"'
 let svg=''
 for(let i=-30;i<30;i++){
 const major=(year+i)%5===0
 svg+='<g '+angle(i)+'><path stroke="'+(i?'#c6c6bc':'var(--orange)')+'" stroke-width="'+(major?2:1)+'" d="M0 -190v'+(major?17:8)+'"/>'
 if(major)svg+='<text y="-151" text-anchor="middle" font-family="monospace" font-size="14" fill="'+(i?'#dddcd2':'var(--lightAccent)')+'">'+(year+i)+'</text>'
 svg+='</g>'
 }
 $('scale').innerHTML=svg+'<path fill="var(--orange)" d="M-6 -196H6L0 -181Z"/>'
}
function render(){
 $('yr').value=year
 $('month').selectedIndex=month
 const n=new Date(Date.UTC(year,month+1,0)).getUTCDate()
 day=Math.min(day,n)
 const date=new Date(Date.UTC(year,month,day))
 $('weekday').textContent=date.toLocaleString('en',{weekday:'long',timeZone:'UTC'})
 $('stamp').textContent=months[month]+' '+day
 $('leap').textContent=new Date(Date.UTC(year,2,0)).getUTCDate()===29?'Leap year':'Common year'
 const delta=Math.abs(+date-$('other').valueAsNumber)/86400000
 $('diff').textContent=isFinite(delta)?delta.toLocaleString('en')+(delta===1?' day':' days'):'Choose date'
 const offset=(new Date(Date.UTC(year,month,1)).getUTCDay()+6)%7
 const grid=$('days')
 grid.innerHTML='Mo Tu We Th Fr Sa Su'.split(' ').map(s=>'<small>'+s+'</small>').join('')+'<span></span>'.repeat(offset)
 for(let i=1;i<=n;i++){
 const b=document.createElement('button')
 b.textContent=i
 b.setAttribute('aria-pressed',i===day)
 b.onclick=()=>{day=i;render();grid.querySelector('[aria-pressed=true]').focus({preventScroll:true})}
 grid.append(b)
 }
 draw()
 window.markNotes?.()
}
function changeYear(y){
 if(Number.isInteger(y))year=Math.min(2400,Math.max(1600,y))
 render()
}
$('yr').onchange=()=>changeYear($('yr').valueAsNumber)
$('yr').onkeydown=e=>{if(e.key==='Enter')e.target.blur()}
$('prev').onclick=()=>changeYear(year-1)
$('next').onclick=()=>changeYear(year+1)
$('month').onchange=()=>{month=$('month').selectedIndex;render()}
$('other').onchange=render
$('today').onclick=()=>{
 const now=new Date()
 year=now.getFullYear();month=now.getMonth();day=now.getDate();render()
}
function step(m){
 const date=new Date(Date.UTC(year,month+m,1)),y=date.getUTCFullYear()
 if(y<1600||y>2400)return
 year=y;month=date.getUTCMonth();render()
}
$('back').onclick=()=>step(-1)
$('forward').onclick=()=>step(1)
const dial=$('dial')
function angle(e){
 const box=dial.getBoundingClientRect()
 return Math.atan2(e.clientY-box.top-box.height/2,e.clientX-box.left-box.width/2)
}
dial.onpointerdown=e=>{
 if(e.target!==dial)return
 dial.setPointerCapture(e.pointerId)
 let last=angle(e),carry=0
 dial.onpointermove=ev=>{
 if(!dial.hasPointerCapture(ev.pointerId))return
 const a=angle(ev),d=a-last
 last=a
 if(!matchMedia("(prefers-reduced-motion: reduce)").matches) $("scale").style.transform="rotate("+Math.atan2(Math.sin(d),Math.cos(d))*30+"deg)"
 carry+=Math.atan2(Math.sin(d),Math.cos(d))*30/Math.PI
 const steps=Math.trunc(carry)
 if(steps){carry-=steps;changeYear(year+steps)}
 }
}
dial.onlostpointercapture=()=>{dial.onpointermove=null;$("scale").style.transform=""}
render()
