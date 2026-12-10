/* BRIDGE-HIV Prism: in-browser analysis engine (offline, no server).
   Purpose: let anyone load a data set into the demo or a laptop and see stratification,
   quality control and correlations before a server exists.
   Honest scope: this is classical statistics and machine learning only
   (k-means with silhouette choice, principal components, Spearman correlation, robust z scores).
   Deep learning, intervention response models, conformal sets, federated learning and fairness
   run in the Python engine (backend/prism/engine.py), which the same data can be sent to. */
(function(){
"use strict";
const STATE_PRIMARY=["total_dna_log","intact_dna_log","ca_rna_log","inducible_log","il6","crp","scd14","cd4cd8_ratio","cd8_act","pd1_cd4","cxcr3_tcm","ncd_count"];
const STATE_ROUTINE=["cd4","cd4_pct","cd8_abs","cd8_pct","cd4cd8_ratio","wbc","hgb","plt","time_suppressed","years_on_art","vl_log"];
const SKIP=/^(enrol_year|lat|lon|income_band|outcome_|vl_censored|visit_count|pregnant|exvivo_)/;
function rng(seed){let a=seed>>>0;return function(){a|=0;a=a+0x6D2B79F5|0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}}
const med=a=>{const b=a.filter(x=>x!=null&&!isNaN(x)).sort((x,y)=>x-y);if(!b.length)return NaN;const m=b.length>>1;return b.length%2?b[m]:(b[m-1]+b[m])/2};
const mean=a=>a.reduce((s,x)=>s+x,0)/a.length;
const sd=a=>{const m=mean(a);return Math.sqrt(a.reduce((s,x)=>s+(x-m)*(x-m),0)/Math.max(1,a.length-1))};
function ranks(v){const idx=v.map((x,i)=>[x,i]).sort((a,b)=>a[0]-b[0]),r=new Array(v.length);let i=0;while(i<idx.length){let j=i;while(j+1<idx.length&&idx[j+1][0]===idx[i][0])j++;const q=(i+j)/2+1;for(let k=i;k<=j;k++)r[idx[k][1]]=q;i=j+1}return r}
function pearson(a,b){const ma=mean(a),mb=mean(b);let sab=0,saa=0,sbb=0;for(let i=0;i<a.length;i++){const x=a[i]-ma,y=b[i]-mb;sab+=x*y;saa+=x*x;sbb+=y*y}return saa&&sbb?sab/Math.sqrt(saa*sbb):0}
function d2(a,b){let s=0;for(let i=0;i<a.length;i++){const x=a[i]-b[i];s+=x*x}return s}
function kmeans(X,k,seed){const n=X.length,R=rng(seed);let C=[X[Math.floor(R()*n)].slice()];while(C.length<k){const D=X.map(x=>Math.min(...C.map(c=>d2(x,c)))),tot=D.reduce((s,x)=>s+x,0);let r=R()*tot,i=0;for(;i<n-1;i++){r-=D[i];if(r<=0)break}C.push(X[i].slice())}
  let lab=new Array(n).fill(0);for(let it=0;it<60;it++){let ch=false;for(let i=0;i<n;i++){let b=0,bd=1e300;for(let c=0;c<k;c++){const d=d2(X[i],C[c]);if(d<bd){bd=d;b=c}}if(lab[i]!==b){lab[i]=b;ch=true}}
    const S=C.map(()=>new Array(X[0].length).fill(0)),N=new Array(k).fill(0);for(let i=0;i<n;i++){N[lab[i]]++;for(let j=0;j<X[0].length;j++)S[lab[i]][j]+=X[i][j]}
    for(let c=0;c<k;c++)if(N[c])C[c]=S[c].map(x=>x/N[c]);if(!ch)break}
  let inertia=0;for(let i=0;i<n;i++)inertia+=d2(X[i],C[lab[i]]);return{lab,C,inertia}}
function silhouette(X,lab,k,seed){const n=X.length,R=rng(seed+5),idx=[...Array(n).keys()];if(n>700){for(let i=n-1;i>0;i--){const j=Math.floor(R()*(i+1));[idx[i],idx[j]]=[idx[j],idx[i]]}idx.length=700}
  let tot=0,cnt=0;for(const i of idx){const sums=new Array(k).fill(0),ns=new Array(k).fill(0);for(const j of idx){if(j===i)continue;sums[lab[j]]+=Math.sqrt(d2(X[i],X[j]));ns[lab[j]]++}
    if(ns[lab[i]]<1)continue;const a=sums[lab[i]]/ns[lab[i]];let b=1e300;for(let c=0;c<k;c++)if(c!==lab[i]&&ns[c])b=Math.min(b,sums[c]/ns[c]);if(b===1e300)continue;tot+=(b-a)/Math.max(a,b);cnt++}return cnt?tot/cnt:0}
function pca2(X){const n=X.length,p=X[0].length,Cv=Array.from({length:p},()=>new Array(p).fill(0));for(const x of X)for(let i=0;i<p;i++)for(let j=i;j<p;j++)Cv[i][j]+=x[i]*x[j]/(n-1);for(let i=0;i<p;i++)for(let j=0;j<i;j++)Cv[i][j]=Cv[j][i];
  const R=rng(11),comps=[],vals=[];let M=Cv.map(r=>r.slice());for(let c=0;c<2;c++){let v=Array.from({length:p},()=>R()-.5);for(let it=0;it<200;it++){const w=M.map(r=>r.reduce((s,x,j)=>s+x*v[j],0)),nm=Math.sqrt(w.reduce((s,x)=>s+x*x,0))||1;v=w.map(x=>x/nm)}
    const lam=M.map(r=>r.reduce((s,x,j)=>s+x*v[j],0)).reduce((s,x,i)=>s+x*v[i],0);comps.push(v);vals.push(lam);M=M.map((r,i)=>r.map((x,j)=>x-lam*v[i]*v[j]))}
  const tr=Cv.reduce((s,r,i)=>s+r[i],0);return{xy:X.map(x=>comps.map(v=>+x.reduce((s,t,j)=>s+t*v[j],0).toFixed(4))),var:vals.map(l=>l/tr)}}
function order(M){const n=M.length;let cl=[...Array(n).keys()].map(i=>[i]);const dist=(a,b)=>{let s=0;for(const i of a)for(const j of b)s+=1-Math.abs(M[i][j]);return s/(a.length*b.length)};
  while(cl.length>1){let bi=0,bj=1,bd=1e9;for(let i=0;i<cl.length;i++)for(let j=i+1;j<cl.length;j++){const d=dist(cl[i],cl[j]);if(d<bd){bd=d;bi=i;bj=j}}const m=cl[bi].concat(cl[bj]);cl=cl.filter((_,i)=>i!==bi&&i!==bj);cl.push(m)}return cl[0]}
const norm=s=>String(s).toLowerCase().replace(/^0+/,"").replace(/[^a-z0-9]/g,"");

function analyse(people,D,opts){
  opts=opts||{};const t0=Date.now(),FIELD={};D.dictionary.fields.forEach(f=>FIELD[f.name]=f);const lab=n=>(FIELD[n]&&FIELD[n].label)||n.replace(/^x_/,"").replace(/_/g," ");
  const recs=people.map(r=>({...r}));const n=recs.length;
  recs.forEach(r=>{if(r.viral_load!=null&&!isNaN(r.viral_load))r.vl_log=Math.log10(Math.max(1,+r.viral_load));if(r.cd4cd8_ratio==null&&r.cd4!=null&&r.cd8_abs)r.cd4cd8_ratio=r.cd4/r.cd8_abs;
    const nc=["tb_history","hypertension","diabetes","ckd","cvd"].filter(k=>r[k]!=null);if(nc.length)r.ncd_count=nc.reduce((s,k)=>s+(+r[k]||0),0)});
  const cols=new Set();recs.forEach(r=>Object.keys(r).forEach(k=>{if(typeof r[k]==="number"&&!SKIP.test(k)&&k!=="viral_load")cols.add(k)}));
  const info=[];cols.forEach(c=>{const v=recs.map(r=>r[c]).filter(x=>typeof x==="number"&&!isNaN(x));if(v.length&&new Set(v).size>1)info.push({c,cov:v.length/n,u:new Set(v).size})});
  const cov=c=>(info.find(x=>x.c===c)||{cov:0}).cov;
  const primary=STATE_PRIMARY.filter(c=>cov(c)>=.5),routine=STATE_ROUTINE.filter(c=>cov(c)>=.5);
  const usePrimary=primary.length>=4,sf=usePrimary?primary:routine,basis=usePrimary?"reservoir, inflammation and immune markers":"routine laboratory markers (no reservoir assays yet)";
  const notes=["This analysis ran inside your browser. Nothing left this device. It uses classical statistics and machine learning only. Deep learning, intervention response models, conformal sets, federated learning and fairness checks run in the Python engine: start it with python backend/run.py and import the same files there."];
  const modules=[],mod=(id,name,ok,have,need)=>modules.push({id,name,status:ok?"ready":"not ready",have,need:ok?"":need});
  const py="run the Python engine on the same data";
  const outc=recs.filter(r=>r.intervention_assigned&&r.outcome_response!=null).length;
  mod("overview","Overview and data completeness",n>=1,n+" participants","Add or import participants");
  mod("states","Persistence state clustering (ML) and map (principal components)",n>=30&&sf.length>=3,n+" participants, "+sf.length+" usable markers","at least 30 participants and 3 markers with 50 percent or more values");
  mod("response","Intervention response models and scorecard (ML and DL)",false,outc+" participants with a randomised outcome",py);
  ["efficiency","monitoring","fairness","suggestions","federated","transfer"].forEach(id=>mod(id,{efficiency:"Efficiency ranking",monitoring:"Anticipated against actual response",fairness:"Fairness by sex, subtype and area",suggestions:"Lab in the loop suggestions",federated:"Federated learning across sites",transfer:"Transfer to an unseen cohort"}[id],false,"needs response models",py));
  const ngeo=recs.filter(r=>r.district).length;mod("geo","Geospatial maps",false,ngeo+" participants with a district","the maps view needs district coordinates and the Python engine");
  mod("batch","Batch effect check",false,"","a processing batch column and the Python engine");
  mod("qc","Quality control and linking",n>=20,n+" participants","at least 20 participants");
  const prof=(name,fields)=>({profile:name,fields:Object.fromEntries(fields.map(f=>[f,+(recs.filter(r=>r[f]!=null&&r[f]!=="").length/Math.max(1,n)).toFixed(2)])),complete:0});
  const profiles=[prof("Routine diagnostics",["participant_id","cohort","age","sex","viral_load","cd4"]),prof("Stratification",["cd4cd8_ratio","intact_dna_log","inducible_log","ca_rna_log","il6","cd8_act"]),prof("Response modelling",["intervention_assigned","outcome_response","outcome_week"]),prof("Geography and livelihood",["country","province","district","area_type","livelihood","income_band"])];
  profiles.forEach(p=>{const v=Object.values(p.fields);p.complete=+(v.reduce((s,x)=>s+x,0)/v.length).toFixed(2)});
  const A={engine:"browser",n,trained_at:new Date().toISOString().slice(0,16).replace("T"," "),seed:7,readiness:{n,profiles,modules,arms:[],modelled:[],markers:sf},codes:[],modelled:[],notes,n_trial:outc,features_used:sf,features_dropped:[],
    states:null,qc:{},linking:null,suppression:null,batch:null,geo:[],scorecards:[],conformal:null,metrics:null,biomarkers:null,efficiency:null,monitoring:null,fairness:null,transfer:null,federated:null,suggestions:null,gaps:null,correlations:null,spatial:null};
  const cnt=k=>{const o={};recs.forEach(r=>{const v=r[k];if(v)o[v]=(o[v]||0)+1});return o};
  A.overview={n,n_trial:outc,by_country:cnt("country"),by_cohort:cnt("cohort"),by_area:cnt("area_type"),by_sex:cnt("sex"),by_subtype:cnt("hiv_subtype"),by_origin:cnt("data_origin"),by_source:cnt("source"),
    completeness:Object.fromEntries(["age","sex","viral_load","cd4","hiv_subtype","years_on_art","intact_dna_log","inducible_log","area_type","country"].map(k=>[k,+(recs.filter(r=>r[k]!=null&&r[k]!=="").length/Math.max(1,n)).toFixed(2)]))};
  /* states */
  if(n>=30&&sf.length>=3){
    const med0=sf.map(c=>med(recs.map(r=>r[c]))),sd0=sf.map((c,j)=>{const v=recs.map(r=>r[c]).filter(x=>x!=null&&!isNaN(x));return sd(v)||1});
    const X=recs.map(r=>sf.map((c,j)=>{const v=r[c]!=null&&!isNaN(r[c])?r[c]:med0[j];return(v-med0[j])/sd0[j]}));
    const mu=sf.map((c,j)=>mean(X.map(x=>x[j])));X.forEach(x=>x.forEach((v,j)=>x[j]=v-mu[j]));
    const kmax=Math.max(2,Math.min(6,Math.floor(n/15))),res={};let best=-2;for(let k=2;k<=kmax;k++){let bk=null;for(let s=0;s<4;s++){const km=kmeans(X,k,100+s);if(!bk||km.inertia<bk.inertia)bk=km}bk.sil=silhouette(X,bk.lab,k,k);res[k]=bk;best=Math.max(best,bk.sil)}
    let kk=2;for(let k=2;k<=kmax;k++)if(res[k].sil>=best-.05)kk=k;const fit=res[kk],sil=fit.sil,strength=sil>=.5?"strong":sil>=.25?"moderate":"weak";
    const lb=c=>lab(c).replace(/ \(.*\)$/,""),counts=new Array(kk).fill(0);fit.lab.forEach(l=>counts[l]++);
    const names=fit.C.map(c=>{const o=c.map((v,j)=>[v,j]).sort((a,b)=>Math.abs(b[0])-Math.abs(a[0])).slice(0,2).filter(x=>Math.abs(x[0])>=.3);return o.length?o.map(x=>(x[0]>0?"high ":"low ")+lb(sf[x[1]])).join(", "):"close to the average"});
    const P=pca2(X);A.states={k:kk,silhouette:+sil.toFixed(4),strength,names,counts,features:sf,basis,feature_labels:sf.map(lb),centroids:fit.C.map(c=>c.map(v=>+v.toFixed(4))),ae_r2:null,pca_var:+(P.var[0]+P.var[1]).toFixed(3),recovery_ari:null,response:[]};
    A.scorecards=recs.map((r,i)=>({id:r.participant_id,state:fit.lab[i],xy:P.xy[i]}));
    if(strength==="weak")notes.push("The states are weakly separated (silhouette "+sil.toFixed(2)+"). With "+n+" participants and "+(usePrimary?"reservoir":"routine")+" markers this is an exploratory grouping, not a finding.")}
  /* correlations */
  const cf=info.filter(x=>x.cov>=.6&&x.u>=5).sort((a,b)=>b.cov-a.cov).slice(0,24).map(x=>x.c);
  if(n>=30&&cf.length>=3){const col=cf.map(c=>recs.map(r=>typeof r[c]==="number"?r[c]:NaN)),M=cf.map(()=>cf.map(()=>0));
    for(let i=0;i<cf.length;i++)for(let j=i;j<cf.length;j++){const a=[],b=[];for(let r=0;r<n;r++)if(!isNaN(col[i][r])&&!isNaN(col[j][r])){a.push(col[i][r]);b.push(col[j][r])}const v=a.length>=10?pearson(ranks(a),ranks(b)):0;M[i][j]=M[j][i]=+v.toFixed(4)}
    const o=order(M),feat=o.map(i=>cf[i]),mat=o.map(i=>o.map(j=>M[i][j])),pairs=[];for(let i=0;i<cf.length;i++)for(let j=i+1;j<cf.length;j++)pairs.push({a:cf[i],b:cf[j],label_a:lab(cf[i]),label_b:lab(cf[j]),rho:M[i][j]});pairs.sort((x,y)=>Math.abs(y.rho)-Math.abs(x.rho));
    A.correlations={features:feat,labels:feat.map(lab),matrix:mat,top_pairs:pairs.slice(0,12),mutual_information:{},note:"Spearman correlations are ordered so that related markers sit together. They show association, not cause."}}
  /* quality control */
  const ranges=[];for(const c of cols){const f=FIELD[c];if(!f||(f.min==null&&f.max==null))continue;const bad=recs.filter(r=>typeof r[c]==="number"&&((f.min!=null&&r[c]<f.min)||(f.max!=null&&r[c]>f.max)));if(bad.length)ranges.push({field:c,label:f.label||c,n:bad.length,ids:bad.slice(0,5).map(r=>r.participant_id)})}
  const cons=[];const chk=(rule,fn,need)=>{const ok=recs.filter(r=>need.every(k=>typeof r[k]==="number"&&!isNaN(r[k])));if(ok.length){const bad=ok.filter(r=>!fn(r));cons.push({rule,checked:ok.length,flagged:bad.length,ids:bad.slice(0,5).map(r=>r.participant_id)})}};
  chk("CD4 count against CD4 percent times lymphocytes",r=>r.cd4<=0||Math.abs(r.cd4-r.cd4_pct/100*r.lymph_abs*1000)/r.cd4<=0.25,["cd4","cd4_pct","lymph_abs"]);
  chk("CD4:CD8 ratio against CD4 count divided by CD8 count",r=>r.cd8_abs<=0||Math.abs(r.cd4/r.cd8_abs-r.cd4cd8_ratio)/Math.max(r.cd4cd8_ratio,.05)<=0.15,["cd4","cd8_abs","cd4cd8_ratio"]);
  const qf=info.filter(x=>x.cov>=.6&&x.u>=5).map(x=>x.c);
  if(n>=20&&qf.length>=2){const stats=qf.map(c=>{const v=recs.map(r=>r[c]).filter(x=>typeof x==="number"&&!isNaN(x)),m=med(v),mad=med(v.map(x=>Math.abs(x-m)))*1.4826||sd(v)||1;return{m,mad}});
    const sc=recs.map((r,i)=>{const z=qf.map((c,j)=>typeof r[c]==="number"&&!isNaN(r[c])?Math.abs((r[c]-stats[j].m)/stats[j].mad):0);const why=z.map((v,j)=>[v,j]).sort((a,b)=>b[0]-a[0]).slice(0,3).filter(x=>x[0]>=2.5).map(x=>({field:qf[x[1]],label:lab(qf[x[1]]),z:+x[0].toFixed(2)}));return{id:r.participant_id,mx:Math.max(...z),why}}).filter(x=>x.why.length).sort((a,b)=>b.mx-a.mx).slice(0,10);
    A.qc.anomalies={queue:sc.map(x=>({id:x.id,score:+(1-Math.exp(-x.mx/4)).toFixed(3),isolation:null,autoencoder:null,why:x.why})),note:"Browser engine: records are ranked by the largest robust z score (distance from the median in units of the median absolute deviation). The isolation forest and autoencoder rank run in the Python engine."}}
  A.qc.consistency=cons;A.qc.ranges=ranges;A.qc.imputation=null;
  const groups={};recs.forEach(r=>{const k=norm(r.participant_id);(groups[k]=groups[k]||[]).push(r.participant_id)});const cv=[];Object.values(groups).forEach(g=>{if(g.length>1)for(let i=1;i<g.length;i++)cv.push({a:g[0],b:g[i],reason:"same code after removing leading zeros, spaces, punctuation or case"})});
  A.linking={code_variants:cv.slice(0,20),probable_same_person:[],note:"Browser engine checks code variants only. Profile based nearest neighbour linking runs in the Python engine."};
  A.model_card={name:"Browser engine",trained_at:A.trained_at,seed:7,participants:n,participant_set_hash:null,dictionary_hash:null,data_origins:Object.keys(cnt("data_origin")),interventions_modelled:[],algorithms:[{name:"k-means with silhouette choice of k",type:"ML"},{name:"Principal components",type:"Statistics"},{name:"Spearman correlation with hierarchical ordering",type:"Statistics"},{name:"Robust z score screening",type:"Statistics"}],intended_use:"Exploring and checking a data set offline before it is loaded on a server. Decision support for researchers only.",limits:["No deep learning, response models, conformal sets, federated learning or fairness checks in the browser.","Results are exploratory and not a clinical tool."],environment:"browser",fairness_flags:[],mean_auc_ensemble:null};
  A.seconds=+((Date.now()-t0)/1000).toFixed(2);return A}
window.PrismLocal={analyse};
})();
