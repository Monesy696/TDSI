import fs from 'node:fs';
const [input,output]=process.argv.slice(2);
const {cells}=JSON.parse(fs.readFileSync(input,'utf8'));
const r=cells.filter(x=>!x.fixed);
const caps=[...new Set(r.map(x=>x.cap))];
const colors=['#314d66','#684795','#947034','#136c64','#ae4c4c'];
const parts=[];
const panels=[['Held-out exact coverage','coverage',1,true],['Net new valid targets','net',19,false],['Mean actual work','used',caps.at(-1),false]];
for(const [j,[title,metric,max,pct]] of panels.entries()){
 const x0=58+365*j, x1=x0+285, y0=48,y1=245;
 const baseline=metric==='net'?-6:0;
 parts.push(`<text x="${x0}" y="23">${title}</text><path d="M${x0} ${y0}V${y1}H${x1}" fill="none" stroke="#8a979f"/>`);
 for(let i=0;i<=4;i++){
  const y=y1-(y1-y0)*i/4,v=baseline+(max-baseline)*i/4;
  parts.push(`<text x="${x0-8}" y="${y+4}" text-anchor="end">${pct?Math.round(v*100)+'%':Math.round(v).toLocaleString('en-US')}</text>`);
 }
 const x=cap=>x0+(x1-x0)*(cap-caps[0])/(caps.at(-1)-caps[0]);
 caps.forEach(cap=>parts.push(`<text x="${x(cap)}" y="266" text-anchor="middle">${cap/1000}k</text>`));
 for(const [i,arm] of ['F','E','A','R0','R1'].entries()){
  const points=r.filter(c=>c.arm===arm).map(c=>{
   const v=metric==='net'?c.gains-c.losses:c[metric];
   return [x(c.cap),y1-(y1-y0)*(v-baseline)/(max-baseline)];
  });
  parts.push(`<polyline points="${points.map(p=>p.join(',')).join(' ')}" fill="none" stroke="${colors[i]}" stroke-width="2"/>`);
  for(const [px,py] of points)parts.push(`<circle cx="${px}" cy="${py}" r="3" fill="${colors[i]}"/>`);
 }
}
for(const [i,arm] of ['F','E','A','R0','R1'].entries())parts.push(`<text x="${409+i*65}" y="319" fill="${colors[i]}">${arm}</text>`);
parts.push('<text x="555" y="291" text-anchor="middle">Common cumulative budget cap (proxy units)</text>');
fs.writeFileSync(output,`<svg xmlns="http://www.w3.org/2000/svg" width="1110" height="333" viewBox="0 0 1110 333"><title>M1 DEV-002 development results</title><rect width="1110" height="333" fill="white"/><g font-family="sans-serif" font-size="12" fill="#253649">${parts.join('')}</g></svg>\n`);
