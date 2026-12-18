/* Desktop only. Run node tests/photo_checks.js. No dependency installation. */
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const box={window:{}};
const js=fs.readFileSync(path.resolve(__dirname,'../mobile_app/photo.js'),'utf8');
vm.runInNewContext(js.replace('window.PhotoCalibration={',
  'window.PhotoCalibration={solve, wcsMap, cutoff, raster, combine, identify,'),box);
const {solve,wcsMap,cutoff,raster,combine,identify}=box.window.PhotoCalibration;
const d=Math.PI/180,width=1000,height=800;
function near(a,b,t=.00001){assert(Math.abs(a-b)<t,a+' differs from '+b)}
function synthetic(az,alt,rotation,FOV){
  // Project independent TAN camera coordinates onto the local horizontal sphere.
  const f=Math.hypot(width,height)/2/Math.tan(FOV*d/2);
  return (x,y)=>{
    const l=(x-width/2)/f,m=(height/2-y)/f;
    const xi=l*Math.cos(rotation*d)-m*Math.sin(rotation*d);
    const eta=m*Math.cos(rotation*d)+l*Math.sin(rotation*d);
    const p=Math.cos(alt*d)-Math.sin(alt*d)*eta;
    return [(az+Math.atan2(xi,p)/d+360)%360,Math.atan2(Math.sin(alt*d)+eta*Math.cos(alt*d),Math.hypot(xi,p))/d];
  };
}
for(const angle of [0,25,90,135,-60]){
  const expected=synthetic(358,42,angle,50.59);
  const pts=[[150,200],[801,254],[330,601],[410,420]].map(([x,y])=>{
    const [az,alt]=expected(x,y);return {x,y,az,alt};
  });
  const result=solve(pts,width,height);
  near(result.fov,50.59);
  near(result.max,0);
  for(const [x,y] of [[0,0],[width,height],[500,400],[110,488]]){
    const ref=expected(x,y),act=result.map(x,y);
    near(ref[0],act[0]);near(ref[1],act[1]);
  }
}
assert.throws(()=>solve([1,2,3].map(x=>({x,y:x,az:x,alt:x})),width,height),/triangle/);
const header=["CTYPE1 = 'RA---TAN-SIP'","CTYPE2 = 'DEC--TAN-SIP'",'IMAGEW = 1000','IMAGEH = 800',
 'CRVAL1 = 123','CRVAL2 = 35','CRPIX1 = 500.5','CRPIX2 = 400.5',
 'CD1_1 = -0.02','CD1_2 = 0','CD2_1 = 0','CD2_2 = 0.02','A_2_0 = 0.0001','END'].join('\n');
const map=wcsMap(header,width,height,(a,b)=>[a,b],true);
near(map(500,400)[0],123);near(map(500,400)[1],35);
assert(map(500,100)[1]>35);
assert(map(550,400)[0]<123);
assert.throws(()=>wcsMap(header,800,1000,()=>{},true),/dimensions/);
const hist=Array(256).fill(0);hist[5]=85;hist[200]=100;
assert(cutoff(hist)>5&&cutoff(hist)<=200);
const section=start=>raster(400,300,(x,y)=>[(start+x/10)%360,45-y/10],i=>Math.floor(i/400)>45&&Math.floor(i/400)<257);
const arc=combine([section(335),section(10)]);
assert.equal(arc[0][0],335);assert.equal(arc.at(-1)[0],50);
for(const [a,low,high] of arc){near(low,20,.6);near(high,40,.6)}
const gap=combine([section(25),section(85)]);
assert(gap.some(([a,b,c])=>a===70&&b===c));
assert.throws(()=>combine([]),/Too little/);
// Generate a DWARF-like uncropped image from the shipped constellation catalog.
// The point spread and false peaks are synthetic, the stellar coordinates are real.
vm.runInNewContext(fs.readFileSync(path.resolve(__dirname,'../mobile_app/sky.js'),'utf8'),box);
const raw=JSON.parse(fs.readFileSync(path.resolve(__dirname,'../catalogs/constellations.json'),'utf8'));
const stars=[...new Map(raw.flatMap(c=>c.stars).map(t=>[t.id,{id:t.id,mag:t.visualMagnitude,ra:t.ra,dec:t.de}])).values()];
function project(ra,dec){
  const [alt,az]=box.window.Sky.position(ra,dec,Date.parse('2026-12-17T22:00:00Z')/1000,43.521567,11.486436);
  return [az,alt];
}
const image=new Uint8Array(width*height).fill(12);
const q0=170*d,h0=42*d,f=Math.hypot(width,height)/2/Math.tan(50.59*d/2);
function plot(x,y,value){
  if(x<=5||y<=5||x>=width-5||y>=height-5)return;
  for(let i=-3;i<=3;i++)for(let j=-3;j<=3;j++){
    const u=Math.floor(x)+i,v=Math.floor(y)+j;
    image[v*width+u]=12+value*Math.exp(-((u+.5-x)**2+(v+.5-y)**2)/2);
  }
}
for(const t of stars){
  const [az,alt]=project(t.ra,t.dec),q=az*d-q0,h=alt*d;
  const z=Math.cos(h)*Math.cos(h0)*Math.cos(q)+Math.sin(h)*Math.sin(h0);
  if(z<=0)continue;
  const x=width/2+f*Math.cos(h)*Math.sin(q)/z;
  const y=height/2-f*(Math.sin(h)*Math.cos(h0)-Math.cos(h)*Math.sin(h0)*Math.cos(q))/z;
  plot(x,y,Math.min(230,170-t.mag*25));
}
plot(31,270,240);plot(549,587,240);
const matches=identify(image,width,height,50.59,stars,project);
const derived=solve(matches.map(p=>{const [az,alt]=project(p.star.ra,p.star.dec);return {...p,az,alt}}),width,height);
const center=derived.map(width/2,height/2);
assert(matches.length>=6);
near(center[0],170,.02);near(center[1],42,.02);
assert.throws(()=>identify(new Uint8Array(width*height),width,height,50.59,stars,project),/peaks/);
console.log(matches.length+' matched stars · '+derived.rms.toFixed(5)+'° RMS');
console.log('Photo calibration checks passed');
