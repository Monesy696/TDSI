const {mRun}=await import(process.env.OLD_MRA);
const rows=[];
for(const seed of [3400,3401,3402])for(const mode of ['flat','hierarchical']){
 const r=mRun(seed,mode,'from_examples',3000);
 rows.push({seed,mode,used:r.used,solved:r.rows.filter(x=>x.exact).length,total:r.total,schemas:r.schemas,cpu:r.cpu});
}
console.log(JSON.stringify(rows,null,2));
