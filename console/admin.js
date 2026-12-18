"use strict";
const $=s=>document.querySelector(s);
let token="", docs=[], urls=[];
function node(tag,text){
  const el=document.createElement(tag);el.textContent=text;return el;
}
function act(fn){return async e=>{
  $("#notice").textContent="";
  try{await fn(e)}catch(err){$("dialog").close();$("#notice").textContent=err.message}
}}
async function api(path,opts={},image=false){
  const res=await fetch("/api/"+path,{...opts,headers:{...opts.headers,Authorization:"Bearer "+token}});
  if(!res.ok) throw new Error(({401:"令牌无效或已撤销",403:"请核对管理权限与站点地址",413:"文件超过 16 MiB",422:"解析失败，请检查 DOCX 及其内嵌图片"})[res.status]||"操作失败，请刷新后重试");
  return image?res.blob():res.json();
}
function button(label,fn){
  const b=node("button",label);b.onclick=act(fn);return b;
}
function render(){
  const list=$("#list");list.replaceChildren();
  for(const doc of docs.filter(d=>d.title.includes($("#filter").value))){
    const row=node("div","");row.className="row";
    const name=node("div",doc.title);
    name.append(node("span",doc.key.slice(0,15)+" · "+doc.blocks+" 个内容块 · "+doc.images+" 处配图"));
    const badge=node("em",doc.live?"已发布":"待审核");if(doc.live)badge.className="live";
    row.append(name,badge,button("核对图文",()=>review(doc)),button(doc.live?"撤回":"发布",async()=>{
      if(!confirm((doc.live?"撤回后员工将无法再通过此 MCP 查询此版本。":"向本项目所有只读用户开放这个版本的正文、表格与原图。")+"\n"+doc.title))return;
      await api("release/"+doc.key,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({live:!doc.live})});
      await refresh();
    }));list.append(row);
  }
  if(!list.children.length)list.append(node("p",docs.length?"没有匹配的文件":"还没有资料，上传一份 Word 开始核对。"));
}
async function review(doc){
  const data=await api("review/"+doc.key);
  $("#title").textContent=doc.title;
  const detail=$("#detail");detail.replaceChildren();
  for(const b of data.blocks){
    detail.append(node("small","#"+b.number+"　"+b.section));
    if(b.sha256){
      detail.append(node("p",(b.gallery?"来源页图集 · ":"")+(b.alt||"无图注")+" · 第 "+b.pos+" 行"));
      const btn=button("查看原图",async()=>{
        const url=URL.createObjectURL(await api("image/"+doc.key+"/"+b.number,{},true));
        urls.push(url);const img=new Image();img.src=url;img.alt=b.section;btn.replaceWith(img);
      });detail.append(btn);
    }else if(b.rows){
      const t=node("table","");for(const cells of b.rows){const tr=t.insertRow();for(const s of cells)tr.insertCell().textContent=s}detail.append(t);
    }else detail.append(node(b.heading?"h3":"p",b.heading||b.text));
    detail.append(node("div",""));
  }
  $("dialog").showModal();$("dialog").scrollTop=0;
}
async function refresh(){
  const info=await api("docs");docs=info.docs;
  $("#login").hidden=true;$("#desk").hidden=false;$("#exit").hidden=false;
  if(info.wiki){$("#wiki").href=info.wiki;$("#wiki").hidden=false}
  const stats=$("#stats");stats.replaceChildren();
  for(const [label,value] of [["文档版本",docs.length],["待审核",docs.filter(d=>!d.live).length],["已发布",docs.filter(d=>d.live).length],["配图引用",docs.reduce((a,b)=>a+b.images,0)]]){
    const n=node("article",label);n.append(node("strong",value));stats.append(n);
  }
  const states={off:"关闭",ok:"正常",waiting:"处理中",error:"异常"};
  $("#status").textContent="目录监听 "+states[info.status.watch]+"　·　图像描述 "+states[info.status.vision]+"　"+Object.keys(info.errors).map(x=>x+" 解析失败").join(" / ");
  render();
}
$("form").onsubmit=act(async e=>{e.preventDefault();token=$("#token").value.trim();$("#token").value="";await refresh()});
$("#exit").onclick=()=>{token="";location.reload()};
$("#upload").onclick=()=>$("#file").click();
$("#file").onchange=act(async()=>{
  const errors=[];$("#upload").disabled=true;
  try{
    for(const f of $("#file").files){
      $("#notice").textContent="正在解析 "+f.name;
      try{await api("upload",{method:"POST",headers:{"X-Filename":encodeURIComponent(f.name)},body:f})}
      catch(e){errors.push(f.name+" · "+e.message)}
    }
    await refresh();$("#notice").textContent=errors.join(" / ");
  }finally{$("#file").value="";$("#upload").disabled=false}
});
$("#refresh").onclick=act(refresh);$("#filter").oninput=render;
$("#close").onclick=()=>$("dialog").close();
$("dialog").onclose=()=>{urls.forEach(URL.revokeObjectURL);urls=[];$("#detail").replaceChildren()};
