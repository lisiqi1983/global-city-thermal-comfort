"use strict";

// The table owns the selection, pagination and ranks. The graphic only lays out its rows.
const rankingGraphic = (() => {
  const panel = document.getElementById("ranking-graphic");
  if (!panel) return {};
  const kind = panel.dataset.kind;
  const el = id => document.getElementById(id);
  const pick = id => el(id).selectedOptions[0].textContent;
  const colors = {paper:"#f7f4ea", ink:"#16382f", muted:"#50655c", line:"#c8cfc1",
    cold:"#81b6e1", coldLine:"#47769b", middle:"#135746", hot:"#b8522f", gold:"#ebc77d", light:"#fffdf7"};
  const fonts = '"Segoe UI", "Noto Sans", "Microsoft YaHei", sans-serif';
  const serif = 'Georgia, "Noto Serif SC", "Songti SC", serif';
  const editions = {annual:"1.1.0",li13:"1.5.0",custom:"1.5.1",monthly:"1.2.0",seasonal:"1.3.0",night:"1.4.0"};
  let flags, flagsTask, coldPattern;
  async function loadFlagAtlas() {
    const response = await fetch(asset("site/flags/v7.6.0/atlas.json"));
    if (!response.ok) return;
    const {codes, width, height, columns, png} = await response.json();
    const image = new Image();
    image.src = png;
    await image.decode();
    flags = {image, width, height, columns, index:new Map(codes.map((code,i)=>[code,i]))};
    document.documentElement.style.setProperty("--place-flag-sheet",'url("'+png+'")');
  }
  function loadFlagsAfterPaint() {
    // The ranking text and bars can paint before the optional atlas competes for bandwidth.
    if (!flagsTask) flagsTask = new Promise(resolve => requestAnimationFrame(() => setTimeout(resolve, 0)))
      .then(loadFlagAtlas).catch(() => {});
    return flagsTask;
  }
  function coldFill(ctx) {
    if (coldPattern) return coldPattern;
    const tile = document.createElement("canvas");
    tile.width = tile.height = 9;
    const brush = tile.getContext("2d");
    brush.fillStyle = colors.cold;
    brush.fillRect(0, 0, 9, 9);
    brush.strokeStyle = colors.coldLine;
    brush.lineWidth = 1.5;
    brush.beginPath();
    for (const x of [-9, 0, 9]) {
      brush.moveTo(x, 9);
      brush.lineTo(x + 9, 0);
    }
    brush.stroke();
    coldPattern = ctx.createPattern(tile, "repeat");
    return coldPattern;
  }
  // The WUP Macao–Zhuhai footprint spans both places. Retain its written statistical group.
  function flagCode(row) { return String(row.city_id)==="11460" ? "" : row.iso3; }
  let pageRows = [], first = 0, matches = 0, groupSize = 689;
  const fmt = (v,n=1) => decimal(v,n);
  const monthName = n => new Intl.DateTimeFormat(locale,{month:"short",timeZone:"UTC"}).format(Date.UTC(2000,n-1,1));
  const rangeName = (a,b) => Number(a) === Number(b) ? monthName(a) : monthName(a)+"–"+monthName(b);
  function score(value) {
    const label = fmt(value,2);
    return Number(value)<100 && label===fmt(100,2) ? "<"+label : label;
  }
  function pct(value) {
    if (value > 0 && value*100 < .05) return "<"+fmt(.1);
    if (value < 1 && value*100 > 99.95) return ">"+fmt(99.9);
    return fmt(value*100);
  }
  function fractions(row) {
    return [Number(row.cold_fraction??row.below_target_fraction),
      Number(row.neutral_fraction??row.target_fraction), Number(row.heat_fraction??row.above_target_fraction)];
  }
  function addPlaceFlag(element,row) {
    const code=flagCode(row);
    if(!code) return;
    const icon=document.createElement("span");
    icon.className="flag-slot";icon.setAttribute("aria-hidden","true");
    element.prepend(icon);
    loadFlagsAfterPaint().then(()=>{
      const index=flags?.index.get(code);
      if(!element.isConnected) return;
      if(index==null) { icon.remove(); return; }
      const columns=flags.columns, rows=Math.ceil(flags.index.size/columns);
      icon.style.backgroundSize=columns*100+"% "+rows*100+"%";
      icon.style.backgroundPosition=(index%columns)/(columns-1)*100+"% "+Math.floor(index/columns)/(rows-1)*100+"%";
      icon.className="place-flag";
    });
  }
  function context() {
    const night = kind === "night", seasonal = kind === "seasonal", sample = pageRows[0];
    const environment = kind === "custom" && sample?.environment;
    let title, period, headline;
    if (kind === "annual" || kind === "li13" || kind === "custom") {
      title = tr(kind === "li13" ? "li.title" : kind === "custom" ? "custom.chartTitle" : "chart.annualTitle");
      period = kind === "custom" && sample && (Number(sample.start_month) !== 1 || Number(sample.end_month) !== 12)
        ? rangeName(sample.start_month, sample.end_month)
        : tr("chart.fullYear");
      headline = tr(kind === "li13" ? "li.chartHeadline" : kind === "custom" ? "custom.chartHeadline" : "chart.annualHeadline");
      if (environment) {
        title = tr("custom.outdoorTitle");
        headline = tr("custom.outdoorHeadline");
      }
    } else if (kind === "monthly") {
      title = tr("chart.monthlyTitle");
      period = pick("month");
      headline = tr("chart.monthlyHeadline", {period});
    } else if (seasonal) {
      title = pick("aim"); period = pick("period")+"  ·  "+pick("profile");
      headline = el("aim").value==="winter_warmth" ? tr("chart.winterHeadline") :
        tr("chart.summerHeadline");
    } else {
      title = tr("chart.nightTitle");
      const mode = el("view").value;
      period = mode === "month" ? pick("month") : mode === "range" ? rangeName(el("start").value,el("end").value) : pick("view");
      headline = tr("chart.nightHeadline");
    }
    const code = el("country").value;
    const scope = code ? countryName(sample) : tr("chart.worldwide");
    const fmtWeight = v => Number(v).toLocaleString(locale);
    const customWeights = kind === "custom" && sample && !environment && (Number(sample.cold_weight) !== 1 || Number(sample.heat_weight) !== 1);
    return {title,headline,period,scope,code,night,seasonal,environment,
      years:kind === "custom" && sample?.years ? sample.years.replace("-", "–") : "2006–2025",
      limits:seasonal ? sample.target_low_c+"–"+sample.target_high_c : kind === "custom" && sample ? sample.target_low_c+"–"+sample.target_high_c : kind === "li13" ? "13–26" : "9–26",
      bandLabel:kind === "custom" && sample ? sample.target_band_label : "",
      bandSlug:kind === "custom" && sample ? sample.band_slug : "",
      steepCold:kind === "custom" && sample && !environment && sample.cold_slope === "steep",
      localMonths:seasonal || (night && el("view").value.startsWith("local-")),
      weights:seasonal || customWeights ? tr("chart.coldLoss")+" ×"+fmtWeight(sample.cold_weight)+" / "+tr("chart.heatLoss")+" ×"+fmtWeight(sample.heat_weight) : ""};
  }
  function paint(canvas, compact=false, count=pageRows.length) {
    if (!pageRows.length) return;
    const info = context(), rows = pageRows.slice(0, compact ? 4 : count);
    const width = compact ? 1200 : 1080, ctx = canvas.getContext("2d");
    function font(size, weight=400, family=fonts) {ctx.font = weight+" "+size+"px "+family;}
    function label(x,y,value,size,color=colors.ink,weight=400,align="left",maxWidth,family=fonts) {
      font(size,weight,family);
      ctx.fillStyle=color; ctx.textAlign=align; ctx.textBaseline="middle";
      if (maxWidth && ctx.measureText(value).width>maxWidth) ctx.fillText(value,x,y,maxWidth);
      else ctx.fillText(value,x,y);
    }
    function wrapped(value,size,width,weight) {
      font(size,weight);
      const result = [];
      let line = "";
      for (const word of Array.from(new Intl.Segmenter(locale,{granularity:"word"}).segment(value),w=>w.segment)) {
        if (line && ctx.measureText(line+word).width>width) {result.push(line.trimEnd());line="";}
        line += line ? word : word.trimStart();
      }
      if (line) result.push(line.trimEnd());
      return result;
    }
    function box(x,y,w,h,color) {ctx.fillStyle=color;ctx.fillRect(x,y,w,h);}
    function flag(code,x,y,w) {
      const index=flags?.index.get(code);
      if(index==null) return 0;
      const {image,width,height,columns}=flags, h=w*height/width;
      ctx.drawImage(image,index%columns*width,Math.floor(index/columns)*height,width,height,x,y-h/2,w,h);
      ctx.strokeStyle="rgba(85,98,92,.45)";ctx.lineWidth=1;ctx.strokeRect(x-.5,y-h/2-.5,w+1,h+1);
      return w+9;
    }
    function rule(x,y,x2,color=colors.line) {box(x,y,x2-x,1,color);}
    function clock(x,y,r) {
      const angle = h => h/24*2*Math.PI-Math.PI/2;
      ctx.lineWidth=5;ctx.strokeStyle="#46645a";ctx.beginPath();ctx.arc(x,y,r,0,2*Math.PI);ctx.stroke();
      ctx.strokeStyle=colors.gold;ctx.lineWidth=9;ctx.beginPath();ctx.arc(x,y,r,angle(info.night?20:7),angle(info.night?26:22));ctx.stroke();
      for(let i=0;i<24;i++) {
        const a=angle(i), outer=r-9, inner=outer-(i%6===0?8:3);
        ctx.strokeStyle="#9ab1a3";ctx.lineWidth=i%6===0?2:1;ctx.beginPath();
        ctx.moveTo(x+inner*Math.cos(a),y+inner*Math.sin(a));ctx.lineTo(x+outer*Math.cos(a),y+outer*Math.sin(a));ctx.stroke();
      }
      for(const h of [0,6,12,18]) {
        const a=angle(h),inner=r*.64;
        label(x+inner*Math.cos(a),y+inner*Math.sin(a),String(h).padStart(2,"0"),r*.22,colors.light,600,"center");
      }
      label(x,y,"24h",r*.32,colors.gold,600,"center");
    }
    // One outer clip keeps tiny categories proportional; segment boundaries use cumulative fractions.
    function strip(x,y,w,h,parts) {
      ctx.save();ctx.beginPath();ctx.roundRect(x,y,w,h,h/2);ctx.clip();
      let left=0, sum=0;
      for (const [i,fraction] of parts.entries()) {
        sum+=fraction;
        const right=i===2?w:Math.round(w*Math.max(0,Math.min(sum,1)));
        box(x+left,y,right-left,h,palette[i]);left=right;
      }
      ctx.restore();
    }
    const outdoor=info.environment;
    const citySize=compact?31:outdoor?33:37, metaSize=compact?21:outdoor?23:25;
    const cityWidth=outdoor ? (compact?375:283) : 405;
    const items=rows.map(r=>{
      const subtitle=info.code ? [] : [countryName(r)];
      if (r.province) {
        const municipality=["Beijing","Chongqing","Shanghai","Tianjin"].includes(r.province) && r.city===r.province;
        if (!municipality) subtitle.push(provinceName(r));
        else if (info.code) subtitle.push(tr("chart.municipality"));
      }
      if (r.iso3==="CHN" && r.climate_area!==r.city) subtitle.push(areaName(r));
      if (info.localMonths) subtitle.push(rangeName(r.start_month,r.end_month));
      const metaWidth=cityWidth-(info.code?0:45);
      const city=wrapped(cityName(r),citySize,cityWidth,600), meta=wrapped(subtitle.join(" · "),metaSize,metaWidth,400);
      return {r,city,meta,parts:outdoor ? null : fractions(r),
        height:compact?74:Math.max(99,city.length*42+meta.length*29+25)};
    });
    const notes=outdoor && !compact ? wrapped(tr("custom.envFactors"),22,width-104,450) : [];
    const notesHeight=notes.length*29;
    const top=compact?245:386, footer=compact?81:168+notesHeight;
    canvas.width=width; canvas.height=compact?630:top+items.reduce((n,i)=>n+i.height,0)+footer;
    const H=canvas.height, edge=compact?46:52, header=compact?165:268, end=width-edge;
    box(0,0,width,H,colors.paper);box(0,0,width,header,colors.ink);
    label(edge,compact?26:39,"GLOBAL CITY THERMAL COMFORT   /   "+info.title,compact?17:22,"#c3d6c7",650,"left",width-320);
    label(end,compact?26:39,info.years || "2006–2025",compact?20:25,colors.light,500,"right");
    rule(edge,compact?46:65,end,"#537568");
    label(edge,compact?87:129,info.headline,compact?48:65,colors.light,700,"left",width-250);
    const scopeY=compact?135:210;
    const scopeOffset=info.code && pageRows.some(flagCode)?flag(info.code,edge,scopeY,compact?36:42):0;
    label(edge+scopeOffset,scopeY,info.scope+"   /   "+info.period,compact?25:32,colors.gold,500,"left",width-245-scopeOffset);
    clock(end-(compact?59:73),compact?103:165,compact?40:59);
    const local=info.code!=="", rankX=edge, nameX=compact?144:148;
    const scoreX=outdoor ? (compact?675:568) : (compact?707:669);
    const barX=outdoor ? (compact?700:591) : (compact?761:710), bw=end-barX;
    const column=outdoor ? bw/outdoorFields.length : 0;
    const countLabel=tr("chart.cities");
    const worldCount=rows[0].worldCount ?? 689, localCount=rows[0].localCount ?? groupSize;
    const sample=local ? info.scope+" "+localCount+"  /  "+tr("chart.world")+" "+worldCount :
      tr("chart.worldwide")+" "+worldCount+" "+countLabel;
    const listing=(first+1)+"–"+(first+rows.length)+" / "+matches;
    const hours=info.night?tr("chart.nightHours"):
      tr("chart.dayHours");
    label(edge,header+(compact?23:32),sample+"    ·    "+hours,compact?21:25,colors.ink,600,"left",width-320);
    const query=(el("search")||el("query")).value.trim();
    const entryLabel=(query ? tr("chart.matchesPrefix") : tr("chart.entriesPrefix"))+" ";
    label(end,header+(compact?23:32),entryLabel+listing,compact?20:24,colors.muted,450,"right",260);
    const legendY=top-(compact?21:27), small=compact?19:23;
    label(rankX,legendY,local?tr("chart.local"):tr("chart.rank"),small,colors.muted,600);
    label(nameX,legendY,tr("chart.cityArea"),small,colors.muted,600);
    label(scoreX,legendY,tr("chart.scoreOutOf100"),small,colors.muted,600,"right",outdoor?130:undefined);
    const palette=outdoor ? [] : [coldFill(ctx),colors.middle,colors.hot];
    function keyedValue(i, y, value, size, weight) {
      font(size,weight);
      const labelWidth=Math.min(ctx.measureText(value).width,bw/3-18);
      const left=barX+bw*(i+.5)/3-(labelWidth+15)/2;
      box(left,y-5,9,10,palette[i]);
      if (i===0) {
        ctx.strokeStyle=colors.coldLine;ctx.lineWidth=1;ctx.strokeRect(left+.5,y-4.5,8,9);
      }
      label(left+15,y,value,size,colors.ink,weight,"left",bw/3-18);
    }
    if (outdoor) {
      outdoorFields.forEach((key,i)=>label(barX+column*(i+.5),legendY,tr("custom."+key),
        compact?18:21,colors.muted,600,"center",column-7));
    } else {
      [tr("chart.cold"),tr("chart.band"),tr("chart.hot")].forEach((name,i)=>keyedValue(i,legendY,name,small,600));
    }
    let y=top;
    for (const [idx,item] of items.entries()) {
      const {r,parts,height,city,meta}=item;
      if(idx%2===0) box(0,y,width,height,"#fffcf4");
      rule(edge,y,end);
      const mid=y+height/2, dataY=compact?mid-6:mid-10;
      const localRank=r.country_rank??r.countryRank??r.localRank;
      const rank=(local?r.graphicLocalTie:r.graphicWorldTie)?"=":"";
      label(rankX,local?mid-8:mid,rank+(local?localRank:r.rank),compact?35:43,colors.ink,400,"left",78,serif);
      if(local) label(rankX,mid+23,tr("chart.worldPrefix")+" "+(r.graphicWorldTie?"=":"")+r.rank,compact?18:20,colors.muted,500,"left",95);
      let cy=compact?mid-13:y+(height-(city.length*42+meta.length*29))/2+20;
      if(compact) {
        label(nameX,meta.length?cy:mid,cityName(r),citySize,colors.ink,650,"left",cityWidth);
        const offset=local?0:flag(flagCode(r),nameX,mid+18,28);
        label(nameX+offset,mid+18,meta.join(" "),metaSize,colors.muted,450,"left",cityWidth-offset);
      } else {
        for(const line of city){label(nameX,cy,line,citySize,colors.ink,650,"left",cityWidth);cy+=42;}
        const offset=local?0:flag(flagCode(r),nameX,cy-5,32);
        for(const line of meta){label(nameX+offset,cy-5,line,metaSize,colors.muted,450,"left",cityWidth-offset);cy+=29;}
      }
      const value=Number(r.comfort_score);
      const nearMax=value<100 && fmt(value,2)===fmt(100,2);
      label(scoreX,nearMax?dataY:mid,score(value),compact?35:40,colors.ink,650,"right",outdoor?130:145);
      if(nearMax) {
        let digits=6;
        while(digits<14 && fmt(value,digits)===fmt(100,digits)) digits++;
        label(scoreX,mid+(compact?22:26),fmt(value,digits),compact?18:21,colors.muted,500,"right",outdoor?130:145);
      }
      if (outdoor) {
        outdoorFields.forEach((key,i)=>{
          const adjustment=r.environment[key];
          const color=key==="base" ? colors.ink : Math.abs(adjustment)<.005 ? colors.muted :
            adjustment>0 ? colors.middle : "#964020";
          label(barX+column*(i+.5),mid,outdoorValue(r.environment,key),compact?24:26,color,550,"center",column-7);
        });
      } else {
        strip(barX,dataY-(compact?9:12),bw,compact?18:25,parts);
        parts.forEach((value,i)=>keyedValue(i,dataY+(compact?23:32),pct(value)+"%",compact?19:24,500));
      }
      y+=height;
    }
    const fy=H-footer;box(0,fy,width,footer,"#e5eadd");
    const valid=tr("chart.validHours");
    const ruleText=tr("chart.ties");
    const bandType=info.seasonal || kind === "li13" || kind === "custom" ? tr("chart.selectedBand") :
      tr(info.night ? "chart.band" : "chart.noStressBand");
    const bandDetail=info.bandLabel
      ? bandType+" "+info.bandLabel+(info.steepCold ? "  ·  "+tr("custom.graphicSteep") : "")
      : bandType+" "+info.limits+" °C"+tr("chart.utci");
    const band=outdoor ? info.bandLabel+"  ·  "+outdoorLabel(outdoor.mask)
      : valid+"  ·  "+bandDetail+(info.weights?"  ·  "+info.weights:"");
    const credit="Global City Thermal Comfort contributors  ·  CC BY 4.0  ·  flag-icons (MIT)";
    if(!compact) {
      label(edge,fy+29,band,25,colors.ink,600,"left",width-2*edge);
      notes.forEach((line,i)=>label(edge,fy+60+i*29,line,22,colors.ink,450,"left",width-2*edge));
      label(edge,fy+63+notesHeight,ruleText,23,colors.ink,450);
      label(edge,fy+103+notesHeight,credit,23,colors.muted,450);
      const route = kind === "li13" ? (locale === "en" ? "" : locale.toLowerCase()+"/")+"li-13/" : kind === "custom" ? (locale === "en" ? "" : locale.toLowerCase()+"/")+"custom/" : "";
      label(edge,fy+139+notesHeight,"lisiqi1983.github.io/global-city-thermal-comfort/"+route,23,colors.muted,450);
    } else {
      label(edge,fy+16,band,19,colors.ink,600,"left",width-2*edge);
      label(edge,fy+39,ruleText,18,colors.ink,450);
      label(edge,fy+63,credit,17,colors.muted);
    }
    const dataEdition = outdoor ? "1.7.0" : editions[kind];
    label(end,compact?fy+63:fy+139,tr("chart.data")+" v"+dataEdition+"  /  "+tr("chart.art")+" "+panel.dataset.artEdition,
      compact?17:21,colors.muted,500,"right");
    canvas.setAttribute("aria-label",info.title+" · "+info.period+" · "+sample+" · "+listing+(outdoor?" · "+band:""));
  }
  const canvas=panel.querySelector("canvas");
  function refresh(rows, start, total, size) {
    pageRows=rows;first=start;matches=total;groupSize=size||689;
    panel.hidden=!rows.length;
    if(panel.open && rows.length) drawWhenReady();
  }
  let awaitingFlags = false;
  async function drawWhenReady() {
    if(!panel.open || !pageRows.length) return;
    paint(canvas);
    if (!flags && !canvas.dataset.flagsReady && !awaitingFlags) {
      awaitingFlags = true;
      await loadFlagsAfterPaint();
      awaitingFlags = false;
      if (panel.open && pageRows.length) paint(canvas);
    }
    if (!awaitingFlags) canvas.dataset.flagsReady = "true";
  }
  panel.addEventListener("toggle",drawWhenReady);
  if(location.hash==="#ranking-graphic") panel.open=true;
  panel.querySelector("button").addEventListener("click",async ()=>{
    await loadFlagsAfterPaint();
    if (!pageRows.length) return;
    paint(canvas);
    const info=context(), filename=["comfort",info.seasonal?el("aim").value:kind,info.bandSlug||"",info.code||"world",info.period,first+1,locale,panel.dataset.artEdition].filter(Boolean).join("-").replace(/[^\p{L}\p{N}.-]+/gu,"-");
    canvas.toBlob(blob=>{
      if(!blob) return;
      const url=URL.createObjectURL(blob), a=document.createElement("a");a.href=url;a.download=filename+".png";a.click();
      setTimeout(()=>URL.revokeObjectURL(url),10000);
    },"image/png");
  });
  function markTies(table) {
    const previousByCountry=new Map();
    let previous;
    for(const row of table) {
      const sameCountry=previousByCountry.get(row.iso3);
      row.graphicWorldTie=!!previous && row.rank===previous.rank;
      row.graphicLocalTie=!!sameCountry && row.rank===sameCountry.rank;
      if(row.graphicWorldTie) previous.graphicWorldTie=true;
      if(row.graphicLocalTie) sameCountry.graphicLocalTie=true;
      previous=row;previousByCountry.set(row.iso3,row);
    }
  }
  return {refresh,paint,markTies,fractions,formatPercent:pct,formatScore:score,addPlaceFlag};
})();
