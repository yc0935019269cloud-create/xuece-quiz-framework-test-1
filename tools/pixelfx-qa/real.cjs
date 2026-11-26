// Screenshots PixelFX on the real battle stage (not a fixture) at the moment each effect is most visible.
const {chromium}=require('playwright'),fs=require('fs'),path=require('path'),{pathToFileURL}=require('url');
const root=path.resolve(__dirname,'../..'),out=path.join(root,'docs/pixelfx/shots');fs.mkdirSync(out,{recursive:true});
(async()=>{const b=await chromium.launch({channel:'msedge',headless:true});const report={errors:[],shots:[]};
for(const width of [1100,390]){const ctx=await b.newContext({viewport:{width,height:900}}),page=await ctx.newPage();page.on('pageerror',e=>report.errors.push(String(e)));
await page.goto(pathToFileURL(path.join(root,'index.html')).href);await page.waitForFunction(()=>typeof App!=='undefined'&&document.querySelector('#screen .panel'));
await page.evaluate(()=>{try{VOL.set('muted',true)}catch(e){}U.clearModals();const q=QB.questions.find(q=>q.type==='single'&&Store.EX[q.exam]);const r=Run.create({mode:'short',subjects:[Store.EX[q.exam].subj],types:['single']},[q.id]);r.spawn();r.s.mon.hp=r.s.mon.maxHp=100000;RunUI.start(r)});
await page.waitForSelector('#stage');await page.waitForTimeout(500);
const shoot=async(name,fire)=>{await page.evaluate(fire);let best=null,bestN=0;const t0=Date.now();
 while(Date.now()-t0<1500){const n=await page.evaluate(()=>{const c=document.querySelector('#stage canvas');if(!c)return 0;const d=c.getContext('2d').getImageData(0,0,c.width,c.height).data;let k=0;for(let i=3;i<d.length;i+=4)if(d[i])k++;return k});
  if(n>bestN*1.15){bestN=n;best=await page.locator('#stage').screenshot()}await page.waitForTimeout(40)}
 await page.waitForTimeout(700);const f=`${width}-${name}.png`;if(best)fs.writeFileSync(path.join(out,f),best);report.shots.push({width,name,pixels:bestN,left:await page.evaluate(()=>!!document.querySelector('#stage canvas'))})};
for(const c of ['knight','mage','ranger','cleric','berserker','assassin','monk','bard'])await shoot('crit-'+c,`void FX.critical('${c}')`);
for(const s of ['orb','fire','ink','frost','spore','needle','swarm','zap','slam'])await shoot('mon-'+s,`void FX.monStrike('${s}')`);
await shoot('ult',"FX.impact('ult',{buzz:false})");
await shoot('level',"PFX.play('level',{at:'hero',speed:5})");
await shoot('chest',"PFX.play('chest',{host:document.getElementById('stage'),speed:6})");
await shoot('combo',"PFX.play('spark',{at:'hero',zoom:1.5})");
await ctx.close()}
fs.writeFileSync(path.join(root,'docs/pixelfx/real-shots.json'),JSON.stringify(report,null,1));console.log('errors',report.errors.length,report.errors[0]||'','none',report.shots.filter(s=>!s.pixels).map(s=>s.width+s.name).join(','),'left',report.shots.filter(s=>s.left).length);await b.close()})().catch(e=>{console.error(e);process.exitCode=1});
