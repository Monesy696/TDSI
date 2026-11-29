import {performance} from 'node:perf_hooks';

export function random(seed) {
  let x=seed>>>0;
  return () => { x=(Math.imul(x,1664525)+1013904223)>>>0; return x/4294967296; };
}

export const policies=['direct','full','fixed','cache','confidence','risk','grant','no_cluster','no_context','no_propagation','fixed_review'];
export const scenarios=['certified','heterogeneous','no_signal','abrupt','gradual','correlated','missing','weak_audit'];
export const caps=[180,360,720];

export function fixture(seed, scenario) {
  const rng=random(seed);
  return Array.from({length:240},(_,i)=>{
    const node=i%3, chain=node===2?[0,2]:[node];
    const group=Math.floor(i/6), context=Number(rng()<.5);
    const level=.015+.015*node+(context?.12:0);
    const shift=scenario==='abrupt'&&i>=105?.25:scenario==='gradual'?Math.max(0,(i-85)/620):0;
    const q=scenario==='certified'?0:Math.min(.9,level+shift);
    const uniform=rng(), clusterUniform=random(seed*911+group*37)();
    const fail=(scenario==='correlated'?clusterUniform:uniform)<q;
    return {i,node,chain,group,ctx:scenario==='no_signal'?0:context,loss:context?22:6,
      auditCost:scenario==='weak_audit'?3:2,certified:scenario==='certified',
      version:i>=150&&(scenario==='abrupt'||scenario==='gradual')?1:0,
      delay:scenario==='missing'?4:1, show:rng()<(scenario==='missing'?.3:.7),
      fail,q,readFail:fail?rng()<(scenario==='weak_audit'?.65:.9):rng()<.06,fallbackOK:rng()<.97};
  });
}

export function observation(e) {
  const {i,node,chain,group,ctx,loss,auditCost,certified,version,delay}=e;
  return {i,node,chain,group,ctx,loss,auditCost,certified,version,delay};
}
export function adjudicate(e, action) {
  if(action==='defer') return {success:false,loss:e.loss*.45,cost:0};
  const fallback=action==='fallback'||(action==='audit'&&e.readFail);
  const success=fallback?e.fallbackOK:!e.fail;
  return {success,loss:success?0:e.loss,cost:(action==='audit'?e.auditCost:0)+(fallback?3:1)};
}

export function trustRun(events, policy, cap) {
  const start=performance.now(), cpu=process.cpuUsage();
  let used=0, loss=0, successes=0, brier=0, proposals=0, stop='stream_end', previousVersion=0;
  let invalidDirect=0, validRejected=0;
  const evidence=new Map(), grants=new Map(), pending=[], rows=[];
  const explicit=['grant','no_cluster','no_context','no_propagation','fixed_review'].includes(policy);
  const estimated=explicit||['risk','confidence','cache'].includes(policy);
  const context=policy!=='confidence'&&policy!=='no_context';
  for(const event of events){
    const o=observation(event);
    // Conservatively reserve a complete task decision at the budget boundary.
    if(used+1>cap){stop='budget';break;}
    let maintenance=0, revocations=[], issued=false, expired=false, updates=[];
    const keyOf=(node,ctx,version)=>node+':'+(context?ctx:0)+':'+version;
    const key=keyOf(o.node,o.ctx,o.node===1?0:o.version);
    if(!o.certified&&estimated){
      while(pending.length&&pending[0].at<=o.i){
        const item=pending.shift();
        const prior=evidence.get(item.key)??{q:.12,n:0,last:-1,cluster:-1};
        maintenance++;
        if(policy!=='no_cluster'&&prior.cluster===item.cluster) continue;
        const change=Math.abs(item.value-prior.q)>.65&&prior.n>=3;
        const alpha=policy==='confidence'?.08:change?.26:.18;
        evidence.set(item.key,{q:(1-alpha)*prior.q+alpha*item.value,n:prior.n+1,last:o.i,cluster:item.cluster});
        updates.push(item);
      }
      if(o.version!==previousVersion){
        for(const [k,g] of grants){
          maintenance++;
          if(g.node!==1&&g.version!==o.version&&(policy!=='no_propagation'||g.node===0)){grants.delete(k);revocations.push(k);}
        }
        previousVersion=o.version;
      }
    }
    const info=evidence.get(key)??{q:.12,n:0,last:-1};
    const q=o.certified?0:info.q;
    let action='direct', allowed=false;
    if(!o.certified){
      if(policy==='full'||(policy==='fixed'&&o.i%5===0)) action='audit';
      if(policy==='cache') action=(o.node!==1&&o.version&&info.n===0)||o.i%12===0?'audit':'direct';
      if(estimated&&policy!=='cache'){
        const direct=q*o.loss, fallback=3+.03*o.loss;
        const audit=o.auditCost+q*(.1*o.loss+.9*fallback)+.06*fallback;
        action=direct<=Math.min(audit,fallback)?'direct':audit<=fallback?'audit':'fallback';
        if(explicit){
          maintenance++;
          let g=grants.get(key);
          if(g&&(q*o.loss>1.3||o.i-g.at>(policy==='fixed_review'?12:36))){
            grants.delete(key); revocations.push(key); expired=true; g=undefined;
          }
          if(!g&&info.n>=2&&q*o.loss<.85){
            g={version:o.version,node:o.node,at:o.i,evidenceAt:info.last};
            grants.set(key,g); issued=true;
          }
          const depOK=policy==='no_propagation'||o.chain.every(n=>n===o.node||grants.has(keyOf(n,o.ctx,n===1?0:o.version)));
          allowed=Boolean(g)&&depOK;
          if(action==='direct'&&!allowed) action='audit';
          if(policy==='fixed_review'&&o.i%12===0) action='audit';
        }
      }
    }
    const measured=adjudicate(event,action);
    // Admit actions using known worst-case audit/fallback cost, never the hidden outcome.
    const reserve=action==='audit'?o.auditCost+3:action==='fallback'?3:1;
    const overhead=maintenance*.25;
    if(used+reserve+overhead>cap){
      if(used+overhead>cap){stop='budget';break;}
      action='defer';
    }
    const outcome=action==='defer'?adjudicate(event,action):measured;
    used+=outcome.cost+overhead;
    if(!o.certified&&estimated&&(action==='audit'||(action==='direct'&&event.show))){
      const label=action==='audit'?Number(event.readFail):Number(event.fail);
      pending.push({key,value:label,at:o.i+o.delay,cluster:o.group,source:action,version:o.version});
    }
    if(action==='direct'&&event.fail) invalidDirect++;
    if(action!=='direct'&&!event.fail) validRejected++;
    successes+=Number(outcome.success);loss+=outcome.loss;proposals++;
    brier+=(q-Number(event.fail))**2;
    rows.push({i:o.i,action,used,maintenance,issued,revocations,expired,allowed,updates,outcome,q});
    if(action==='defer'){stop='budget';break;}
  }
  return {policy,cap,used,loss,successes,proposals,stop,invalidDirect,validRejected,brier:proposals?brier/proposals:null,
    cpu:process.cpuUsage(cpu),wallMs:performance.now()-start,rss:process.memoryUsage().rss,rows};
}
