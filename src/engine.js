function solve(s, degrees=true){
 if(s.length>512)throw Error()
 let tokens=s.replaceAll('×','*').replaceAll('÷','/').replaceAll('−','-').match(/(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?|[a-z]+|\S/g)||[],i=0
 function parse(min=0){
 let t=tokens[i++],x,angle=v=>degrees?v*Math.PI/180:v
 let fn={sin:v=>Math.sin(angle(v)),cos:v=>Math.cos(angle(v)),tan:v=>Math.abs(Math.cos(angle(v)))<1e-15?NaN:Math.tan(angle(v)),sqrt:Math.sqrt,log:Math.log10,ln:Math.log}
 if(t==='-')x=-parse(3)
 else if(t==='('||Object.hasOwn(fn,t)){if(t!=='('&&tokens[i++]!=='(')throw Error();x=parse();if(tokens[i++]!==')')throw Error();if(t!=='(')x=fn[t](x)}
 else x=t==='π'?Math.PI:t==='e'?Math.E:Number(t)
 if(!isFinite(x))throw Error()
 while(i<tokens.length){
 let op=tokens[i],p={'+':1,'-':1,'*':2,'/':2,'^':3,'%':4}[op]
 if(!p||p<min)break
 i++
 if(op==='%'){x/=100;continue}
 let v=parse(p+(op==='^'?0:1))
 x=op==='+'?x+v:op==='-'?x-v:op==='*'?x*v:op==='/'?x/v:x**v
 if(!isFinite(x))throw Error()
 }
 return x
 }
 let ans=parse();if(i!==tokens.length)throw Error();return ans
}
const format=x=>Number.isFinite(x)?String(+x.toPrecision(13)):'Out of range'
