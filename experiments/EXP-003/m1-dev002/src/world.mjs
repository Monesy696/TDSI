export const N=11, MAX=6;
export const defs=[['A',3],['B',3],['C',3],['M',3],['N',1],['D',1]];
export const atoms=defs.flatMap(([op,n])=>Array.from({length:n},(_,k)=>[op,k]));
export const counts=Object.fromEntries(defs);
export function publicStep(x,op,k){
  switch(op){
    case 'A':return (x+k+1)%11;
    case 'B':return (x*(k+2))%11;
    case 'C':return x<k+4?x:((x+x+k)%11);
    case 'M':return (x*x+k)%11;
    case 'N':return (11-x)%11;
    case 'D':return Math.floor(x/2);
    default:throw Error('invalid primitive');
  }
}
export const domain=Array.from({length:N},(_,i)=>i);
export const signature=x=>x.join(',');
export function random(seed){
 let x=seed>>>0;return ()=>{x=(Math.imul(x,1664525)+1013904223)>>>0;return x/4294967296;};
}
