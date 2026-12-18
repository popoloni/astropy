/* Both chart types use the exact same clear intervals as the scheduler. */
window.Charts=(()=>{
  const ink=['#63e1c5','#a4bbff','#e7a5df','#a9dc78','#ef8880','#80cfef','#c4affe'];
  const color=i=>ink[i%ink.length];
  const wrap=a=>(a%360+360)%360;
  const L=31,R=352,T=10,B=159;
  const y=h=>B-(B-T)*h/90;
  const f=n=>n.toFixed(2);
  const x=(plan,m)=>L+(R-L)*m/plan.minutes;
  const format=h=>Math.round(h*10)/10+'°';
  function svg(title,content,caption,cls){
    return `<div class="${cls}"><h3>${title}</h3>
      <svg class="chart" style="max-height:370px" aria-label="${title}" role="img" viewBox="0 0 374 190">
      <g fill="#aec4d7" font-size="10.5" text-anchor="middle">${content}</g></svg>
      <small class="normal-key">${caption}</small><small class="red-key">${cls==='alt-chart'
        ?'Local clock · bright segments are clear. Long dashes show the Moon. For a single target, dots mark the opening and the band at the base shows lunar interference.'
        :'Azimuth from true north · shading shows the opening before frame clearance. Dots mark entry. Long dashes show the Moon.'}</small></div>`;
  }
  function base(){
    let s='<rect x="31" y="10" width="321" height="149" fill="#091624" rx="3"/>';
    for(let i=0;i<=90;i+=15)s+=`<path d="M31 ${f(y(i))}H352" stroke="#284256" stroke-width=".6"/><text x="13" y="${f(y(i)+3.6)}">${i}°</text>`;
    return s;
  }
  function line(points,map,c,w,dash,focus){
    let d='',prev=null;
    for(const pt of points){
      const a=map(pt),b=y(pt[1]);
      if(a<L-.01||a>R+.01||b>B||b<T){prev=null;continue}
      const u=f(a),v=f(b);
      d+=(prev==null||Math.abs(a-prev)>170?'M':'L')+u+' '+v;
      prev=a;
    }
    if(!d)return '';
    return `<path stroke="${c}" stroke-width="${w}" stroke-linejoin="round" stroke-linecap="round" fill="none" d="${d}" ${dash?'stroke-dasharray="4 3"':''}/>`+
      (focus?`<path data-focus="${esc(focus)}" stroke="transparent" stroke-width="6" fill="none" d="${d}"/>`:'');
  }
  function altitude(p,rows){
    const single=rows.length===1,t=rows[0], X=m=>x(p,m), map=v=>X(v[0]);
    let s=base(),last=-100;
    if(single){
      for(const [a,b] of t.windows)s+=`<rect x="${f(X(a))}" y="10" width="${f(X(b)-X(a))}" height="149" fill="#57d1b4" opacity=".12"/>`;
      for(const [a,b] of t.moon)s+=`<rect x="${f(X(a))}" y="154" width="${f(X(b)-X(a))}" height="5" fill="#ffbf78"/>`;
    }
    const change=p.start.split(' ')[1]!==p.end.split(' ')[1];
    const repeats=p.ticks.filter((q,i,all)=>all.some(z=>z!==q&&q[1].slice(0,5)===z[1].slice(0,5)));
    for(const [m,label] of [[0,p.start],...p.ticks,[p.minutes,p.end]]){
      const [hm,zone]=label.split(' '),at=X(m),tick=m===0||m===p.minutes;
      const twice=repeats.some(q=>q[0]===m);
      if(!tick&&!twice&&(at-last<40||R-at<39||repeats.some(q=>Math.abs(X(q[0])-at)<37)))continue;
      last=at;
      s+=`<path d="M${f(at)} 10V159" stroke="#435c73" stroke-width=".55"/><text x="${f(at)}" y="173">${twice?hm.slice(0,2):hm}</text>`;
      if(change)s+=`<text x="${f(at)}" y="185" font-size="8.5">${esc(zone)}</text>`;
    }
    if(single){
      s+=line(t.nightTrack,map,'#8397ac',1.65,true);
      // The changing ceiling and lower edge at the target azimuth.
      let upper='',lower='',was=false;
      for(const [m,h,a] of t.nightTrack){
        const limits=Sky.bounds(p.profile,a);
        if(!limits){was=false;continue}
        const part=(was?'L':'M')+f(X(m))+' ';
        upper+=part+f(y(limits[1]));lower+=part+f(y(limits[0]));was=true;
      }
      s+=`<path d="${upper} ${lower}" stroke="#c7a6eb" fill="none" opacity=".75" stroke-dasharray="2 3" stroke-width="1"/>`;
    }
    for(let i=rows.length-1;i>=0;i--){
      for(const run of rows[i].tracks)s+=line(run,map,color(i),single?2.45:1.55,false,single?null:rows[i].name);
    }
    s+=line(p.moon.track,map,'#ffbf78',1.3,true);
    return svg('Altitude over time',s,single?'Local clock · bright segments clear the opening. Violet dots mark the upper and lower edges along the path. Amber shows the Moon and any interference along the base.':'Local clock · each segment is a continuous imaging interval. The dashed amber curve is the Moon.','alt-chart');
  }
  function path(p,rows){
    const g=p.profile,rad=180/Math.PI;
    let a,b;
    if(g.mode==='physical'){
      a=g.heading-rad*Math.atan(g.left/(g.leftDepth||g.depth));b=g.heading+rad*Math.atan(g.right/(g.rightDepth||g.depth));
    }else if(g.mode==='mask'){a=g.mask[0][0];b=g.mask[g.mask.length-1][0]}
    else [a,b]=g.limits.slice(2);
    const span=Math.min(360,(wrap(b-a)||360)+10),origin=span===360?0:a-5;
    const X=v=>L+wrap(v-origin)*(R-L)/span;
    let s=base(),d='';
    for(let i=0;i<321;i++){
      const limits=Sky.bounds(g,wrap(origin+(i+.5)*span/321));
      if(limits)d+='M'+(L+i+.5)+' '+f(y(limits[0]))+'V'+f(y(limits[1]));
    }
    s+=`<path d="${d}" stroke="#184140" stroke-width="1.025" opacity=".8"/>`;
    for(const poly of g.blocks){
      let prev=X(poly[0][0]),d='';
      poly.forEach(([az,h],i)=>{
        let px=X(az);
        px+=Math.round((prev-px)*span/360/321)*(360*321/span);
        d+=(i?'L':'M')+f(px)+' '+f(y(h));prev=px;
      });
      const step=360*321/span;
      s+='<svg x="31" y="10" width="321" height="149" viewBox="31 10 321 149">'+[-step,0,step].map(k=>`<path d="${d}Z" fill="#622f43" stroke="#e78682" stroke-width=".8" transform="translate(${k},0)"/>`).join('')+'</svg>';
    }
    const tick=span>250?60:span>130?30:span>75?15:span>40?10:5;
    for(let h=Math.ceil(origin/tick)*tick;h<origin+span-.001;h+=tick){
      const at=f(X(h));
      s+=`<path d="M${at} 10V159" stroke="#5d7b8b" stroke-width=".55"/><text x="${at}" y="176">${format(wrap(h))}</text>`;
    }
    const map=pt=>X(pt[2]);
    for(let i=rows.length-1;i>=0;i--){
      const t=rows[i];
      if(rows.length===1)s+=line(t.nightTrack,map,'#8397ac',1.45,true);
      for(const run of t.tracks){
        s+=line(run,map,color(i),rows.length===1?2.6:1.5,false,rows.length>1?t.name:null);
        s+=`<circle cx="${f(map(run[0]))}" cy="${f(y(run[0][1]))}" r="2" fill="${color(i)}"/>`;
      }
    }
    s+=line(p.moon.track,map,'#ffbf78',1.35,true);
    return svg('Altitude by azimuth',s,'Azimuth from true north · teal shows the opening before frame clearance. Dots mark entry. Red marks exclusions.','path-chart');
  }
  return {altitude,path,color};
})();
