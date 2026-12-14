const desktop=location.hash==='#desktop'
$('pin').hidden=!desktop
$('pin').onclick=()=>{location.hash='togglePin'}
function stored(key){
 try{return JSON.parse(localStorage.getItem('orbit.'+key))||[]}catch{return []}
}
function saveList(key,items){
 try{localStorage.setItem('orbit.'+key,JSON.stringify(items));return true}
 catch{return false}
}
let notes=stored('notes1'),active=0
const paper=$('paper'),selector=$('notelist')
function listNotes(){
 selector.replaceChildren()
 notes.forEach((n,i)=>{
 if(n.toLowerCase().includes($('find').value.toLowerCase()))
 selector.add(new Option(n.split('\n')[0].slice(0,55)||'Untitled',i))
 })
 selector.value=String(active)
}
function openNote(i){
 active=i
 paper.value=notes[i]||''
 listNotes()
}
function saveNotes(){
 $('saved').textContent=saveList('notes1',notes)?'Saved locally':'Storage unavailable. Export now to keep changes.'
 listNotes()
}
function createNote(text=''){
 $('find').value=''
 notes.unshift(text)
 openNote(0)
 saveNotes()
 paper.focus()
}
$('find').oninput=()=>{
 listNotes()
 if(selector.options.length)openNote(+selector.options[0].value)
 else{paper.value='';active=-1}
 paper.disabled=active<0
}
selector.onchange=()=>openNote(+selector.value)
$('newNote').onclick=()=>{paper.disabled=false;createNote()}
paper.oninput=()=>{notes[active]=paper.value;saveNotes()}
$('trash').onclick=()=>{
 if(notes[active]!==undefined&&confirm('Delete this note?')){
 notes.splice(active,1);$('find').value='';openNote(0);saveNotes()
 }
}
$('backup').onclick=()=>download('Orbit-notes.json',JSON.stringify({version:1,notes},null,2))
$('restore').onclick=()=>$('notefile').click()
$('notefile').onchange=async e=>{
 const f=e.target.files[0]
 if(!f)return
 try{
 if(f.size>5000000)throw Error()
 const text=await f.text()
 const data=/\.txt$/i.test(f.name)?{version:1,notes:[text]}:JSON.parse(text)
 if(data.version!==1||!Array.isArray(data.notes)||!data.notes.every(n=>typeof n==='string'))throw Error()
 notes=[...new Set([...data.notes,...notes])]
 $('find').value='';paper.disabled=false;openNote(0);saveNotes()
 }catch{$('saved').textContent='Choose a text file or Orbit notes backup under 5 MB.'}
 e.target.value=''
}
openNote(0)
window.addEventListener('storage',e=>{
 if(e.key==='orbit.notes1'){notes=stored('notes1');openNote(0)}
})
document.addEventListener('keydown',e=>{
 if(e.altKey&&e.key==='n'){e.preventDefault();tabs[7].click();$('newNote').click()}
})
const series=stored('series1'),ticker=$('ticker'),since=$('since')
function parseCSV(text){
 const lines=text.trim().split(/\r?\n/)
 if(/^date,value$/i.test(lines[0]))lines.shift()
 const rows=new Map()
 for(const line of lines){
 const [date,v,...extra]=line.trim().split(',')
 if(extra.length||!/^\d{4}-\d\d-\d\d$/.test(date)||!isFinite(Date.parse(date))||new Date(date).toISOString().slice(0,10)!==date||!v?.trim()||!Number.isFinite(+v))throw Error('Expected YYYY-MM-DD,value on each row.')
 rows.set(date,+v)
 }
 if(!rows.size||rows.size>50000)throw Error('Choose 1 to 50,000 observations.')
 return [...rows].sort(([a],[b])=>a.localeCompare(b))
}
async function linked(url){
 if(new URL(url).protocol!=='https:')throw Error('Use HTTPS.')
 const response=await fetch(url,{credentials:'omit',referrerPolicy:'no-referrer',cache:'no-store',signal:AbortSignal.timeout(15000)})
 if(!response.ok)throw Error('Feed unavailable.')
 return parseCSV(await response.text())
}
function storeSeries(){
 $('warning').textContent=saveList('series1',series)?'':'Storage full. Data available this session only.'
}
function current(){return series[ticker.selectedIndex]}
function displaySeries(i=0){
 options('ticker',series.map(s=>s.name))
 ticker.selectedIndex=i
 $('source').hidden=!!current()
 $('plot').hidden=!current()
 $('cancelSeries').hidden=!current()
 range(12)
}
function range(monthsBack){
 if(!current())return
 const end=new Date(current().rows.at(-1)[0])
 const d=end.getUTCDate()
 end.setUTCDate(1)
 end.setUTCMonth(end.getUTCMonth()-monthsBack)
 end.setUTCDate(Math.min(d,new Date(Date.UTC(end.getUTCFullYear(),end.getUTCMonth()+1,0)).getUTCDate()))
 since.value=end.toISOString().slice(0,10)
 plot()
}
function plot(){
 if(!current())return
 const {rows,unit,url}=current(),last=rows.at(-1)
 const selected=rows.filter(r=>r[0]<=since.value).at(-1)
 const formatValue=v=>v.toLocaleString('en',{maximumSignificantDigits:10})+' '+unit
 $('quote').textContent=formatValue(last[1])
 $('asof').textContent=last[0]+(url?' · Linked feed':' · Imported data')
 const valid=selected&&since.value<=last[0]
 $('clip').disabled=!valid
 $('change').textContent=valid?formatValue(last[1]-selected[1])+(selected[1]?' ('+((last[1]-selected[1])/Math.abs(selected[1])*100).toFixed(2)+'%)':''):'Outside available dates'
 $('details').textContent=valid?selected[0]+' · '+formatValue(selected[1]):rows[0][0]+' through '+last[0]
 const points=valid?rows.slice(rows.indexOf(selected)):rows
 const ys=points.map(r=>r[1]),lo=Math.min(...ys),hi=Math.max(...ys)
 const start=Date.parse(points[0][0]),span=Date.parse(last[0])-start
 const path=points.map(([d,v])=>[6+348*(Date.parse(d)-start)/(span||1),hi===lo?55:103-96*(v-lo)/(hi-lo)].join(',')).join(' ')
 $('chart').innerHTML='<polyline points="'+path+'" fill="none" stroke="var(--lightAccent)" stroke-width="2"/><circle cx="'+(span?354:6)+'" cy="'+path.split(',').at(-1)+'" r="3" fill="white"/>'
}
$('addSeries').onclick=()=>{$('source').hidden=false;$('plot').hidden=true}
$('cancelSeries').onclick=()=>displaySeries(ticker.selectedIndex)
$('source').onsubmit=async e=>{
 e.preventDefault()
 try{
 const url=$('feed').value,file=$('csv').files[0]
 if(Boolean(url)===Boolean(file))throw Error('Choose a file or an address.')
 const rows=url?await linked(url):parseCSV(await file.text())
 series.unshift({name:$('seriesName').value,unit:$('unit').value,url,rows})
 e.target.reset();storeSeries();displaySeries()
 }catch(err){$('warning').textContent=err.message}
}
$('forget').onclick=()=>{
 if(confirm('Remove this series from Orbit?')){series.splice(ticker.selectedIndex,1);storeSeries();displaySeries()}
}
$('clip').onclick=()=>{
 const text=[current().name,'@'+since.value,$('asof').textContent,$('quote').textContent,$('details').textContent,$('change').textContent].join('\n')
 tabs[7].click();paper.disabled=false;createNote(text)
}
ticker.onchange=()=>displaySeries(ticker.selectedIndex)
since.oninput=plot
;[1,12,60,120].forEach((n,i)=>$('ranges').children[i].onclick=()=>range(n))
$('toMarket').onclick=()=>{
 tabs[6].click()
 since.value=new Date(Date.UTC(year,month,day)).toISOString().slice(0,10)
 plot()
}
displaySeries()
async function refresh(){
 const item=current()
 if(!item?.url||$('markets').hidden)return
 try{item.rows=await linked(item.url);storeSeries();plot()}
 catch{$('warning').textContent='Feed unavailable. Showing saved observations.'}
}
tabs[6].addEventListener('click',refresh)
setInterval(refresh,300000)

// A date tag remains readable when the note leaves Orbit.
function tag(d){
 return '@'+new Date(Date.UTC(year,month,d)).toISOString().slice(0,10)
}
window.markNotes=()=>{
 const dates=new Set(notes.flatMap(n=>n.match(/@\d{4}-\d\d-\d\d/g)||[]))
 document.querySelectorAll('#days button').forEach(b=>b.classList.toggle('marked',dates.has(tag(+b.textContent))))
 const count=notes.filter(n=>n.includes(tag(day))).length
 $('dateNote').textContent=count?'View notes ('+count+')':'Add note'
}
$('dateNote').onclick=()=>{
 tabs[7].click()
 paper.disabled=false
 const t=tag(day)
 if(notes.some(n=>n.includes(t))){
 $('find').value=t
 $('find').oninput()
 }else{
 createNote('\n'+t)
 paper.setSelectionRange(0,0)
 }
}
tabs[0].addEventListener('click',window.markNotes)
window.markNotes()
function appearance(){
 const color=$('tint').value
 document.getElementById("hexCode").value=color.toUpperCase()
 const root=document.documentElement
 root.style.setProperty('--orange',color)
 const channels=color.slice(1).match(/../g).map(v=>parseInt(v,16)/255)
 const [r,g,b]=channels.map(x=>x<=0.04045?x/12.92:((x+0.055)/1.055)**2.4)
 root.style.setProperty('--contrast',.2126*r+.7152*g+.0722*b>.179?'#000000':'white')
 $('theme').setAttribute('aria-pressed',root.classList.contains('dark'))
 try{localStorage.setItem('orbit.appearance',JSON.stringify({color,dark:root.classList.contains('dark')}))}catch{}
}
const preferences=stored('appearance')
if(preferences.color)$('tint').value=preferences.color
document.documentElement.classList.toggle('dark',!!preferences.dark)
$('theme').onclick=()=>{document.documentElement.classList.toggle('dark');appearance()}
$('tint').oninput=appearance
appearance()
const palette=$('palette')
function positionPalette(){
 const rect=$('swatch').getBoundingClientRect()
 palette.style.left=Math.max(4,Math.min(innerWidth-274,rect.right-135))+'px'
 palette.style.top=Math.max(4,rect.bottom+10)+'px'
}
palette.addEventListener('beforetoggle',positionPalette)
window.addEventListener('resize',positionPalette)
function applyAccent(value){
 if(typeof value!=='string'||!/^#[0-9a-f]{6}$/i.test(value)){
  $('colorError').textContent='Expected #RRGGBB.'
  return
 }
 $('colorError').textContent=''
 $('tint').value=value
 appearance()
}
$('resetTint').onclick=()=>applyAccent($('tint').defaultValue)
$('hexCode').onchange=e=>applyAccent(e.target.value)
$('hexCode').onkeydown=e=>{if(e.key==='Enter')e.target.blur()}
$('writeTint').onclick=()=>download('Orbit-palette.json',JSON.stringify({version:1,accent:$('tint').value.toUpperCase()},null,2))
$('readTint').onclick=()=>$('tintFile').click()
$('tintFile').onchange=async e=>{
 const file=e.target.files[0]
 if(!file)return
 try{
  if(file.size>4096)throw Error()
  const data=JSON.parse(await file.text())
  if(data.version!==1)throw Error()
  applyAccent(data.accent)
 }catch{$('colorError').textContent='Invalid palette file.'}
 e.target.value=''
}
