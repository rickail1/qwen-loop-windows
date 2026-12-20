"use strict";
const fs=require("node:fs/promises"), path=require("node:path"), crypto=require("node:crypto");
const exec=require("node:util").promisify(require("node:child_process").execFile);
const hash=data=>crypto.createHash("sha256").update(data).digest("hex");
const uuid=/^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/;
const pending=new Map();
const threads=path.resolve(__dirname,"../Data/threads");

async function checkDir(dir){
  if((await fs.realpath(dir)).toLowerCase()!==dir.toLowerCase())throw Error("附件目录已改变");
}
async function inspect(python,data){
  try{
    const task=exec(python,["-I","-B",path.join(__dirname,"intake.py")],
      {windowsHide:true,timeout:20000,maxBuffer:30*1024**2});
    task.child.stdin.on("error",()=>{});
    task.child.stdin.end(data);
    return JSON.parse((await task).stdout);
  }catch{return {reason:"本机图片解码组件不可用或超时"}}
}

async function receive(req,body,python,documentTypes){
  const url=new URL(req.url,"http://localhost");
  if(url.pathname==="/retain"){
    const {thread,ids}=JSON.parse(await body(req,65536));
    if(!uuid.test(thread)||!Array.isArray(ids))throw Error("附件会话无效");
    const dir=path.join(threads,thread);
    await checkDir(dir);
    const target=path.join(dir,"originals");
    await fs.mkdir(target,{recursive:true});
    await checkDir(target);
    const items=[];
    for(const id of new Set(ids)){
      const item=pending.get(id);
      if(!item||!uuid.test(id))throw Error("请重新添加已失效的附件");
      const {file,info}=item;
      const dst=path.join(target,info.digest+".bin");
      try{await fs.copyFile(file,dst,require("node:fs").constants.COPYFILE_EXCL)}
      catch(e){if(e.code!=="EEXIST")throw e}
      if((await fs.lstat(dst)).isSymbolicLink()||hash(await fs.readFile(dst))!==info.digest)throw Error("原件回读不一致");
      await fs.writeFile(path.join(target,id+".json"),JSON.stringify(info),{flag:"wx"}).catch(async e=>{
        if(e.code!=="EEXIST"||await fs.readFile(path.join(target,id+".json"),"utf8")!==JSON.stringify(info))throw e;
      });
      items.push(info);
    }
    await release(ids);
    return {items};
  }
  if(url.pathname==="/discard"){await release(JSON.parse(await body(req,65536)));return {released:true}}
  const name=url.searchParams.get("name")||"";
  if(!name||name.length>200||/[<>:"/\\|?*\x00-\x1f]/.test(name)||/[. ]$/.test(name)
    ||/^(con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\.|$)/i.test(name))throw Error("文件名无效");
  const doc=documentTypes.includes(name.toLowerCase().split(".").pop());
  const data=await body(req,200*1024**2);
  if(!data.length)throw Error("文件为空");
  const digest=hash(data);
  if(url.pathname==="/inspect"){
    const result=data.length<=20*1024**2?await inspect(python,data):{reason:"超过 20 MiB 视觉处理限制"};
    return {...result,digest,doc:doc&&!result.mime};
  }
  if(url.searchParams.get("digest")!==digest)throw Error("添加时文件已改变");
  const id=crypto.randomUUID(),dir=await fs.mkdtemp(path.resolve(__dirname,"../Data/intake-"));
  const file=path.join(dir,doc?name:"original.bin");
  const info={id,name,digest,size:data.length};
  pending.set(id,{file,info});
  await fs.writeFile(file,data,{flag:"wx"});
  return {id,path:file};
}
async function release(ids=pending.keys()){
  for(const id of ids){
    const item=pending.get(id);
    if(!item)continue;
    await fs.unlink(item.file).catch(()=>{});
    await fs.rmdir(path.dirname(item.file)).catch(()=>{});
    pending.delete(id);
  }
}
module.exports={receive,release};

// Checked Jan 0.8.8 integration. File selectors only choose bytes.
// Keep Jan's audio/video and project ingestion, and its document parser.
function patchPicker(src,replace){
  const swap=(start,end,text)=>{
    const i=src.indexOf(start),j=src.indexOf(end,i);
    if(i<0||j<i)throw Error("Jan attachment adapter mismatch");
    src=replace(src,src.slice(i,j),text);
  };
  src=replace(src,'bd=async g=>{const P=ft[g];','bd=async g=>{const P=ft[g];window.__janDiscard(P);');
  swap('fs=g=>{switch(g.toLowerCase().split(".").pop())','hr=p.useCallback(async g=>','');
  swap('hr=p.useCallback(async g=>','hs=g=>',`hr=async g=>{
    const {paths,attachments}=await window.__janIntake(g,{vision:nt,program:Uo.getState().shellEnabled&&!!document.querySelector('[data-jan-managed-qwen="true"]'),docs:gd,imageLimit:lr,docLimit:cs,
      error:(title,description)=>De.error(title,{description})});
    if(attachments.length){
      qe(je,old=>[...old,...attachments]);
      if(!u&&W)for(const item of attachments.filter(a=>a.type==="image")){
        try{await j.uploads().ingestImage(W,item)}catch(err){De.error(item.name,{description:err.message})}
      }
    }
    if(paths.length)await wd(paths);
  },`);
  swap('kd=p.useCallback(async()=>','Mt=nt||ds||fr,',`kd=async paths=>{
    const selected=paths||await j.dialog().open({multiple:true,filters:[{name:"Files",extensions:["*"]}]});
    if(!selected)return;
    const files=[];
    for(const path of [selected].flat()){
      try{
        const stat=await bt.fileStat(path);
        if(Number(stat?.size)>200*1024**2)throw Error("超过 200 MiB");
        const {convertFileSrc}=await import("./index-CAlrZ3p5.js").then(m=>m.N);
        const response=await fetch(convertFileSrc(path));
        if(!response.ok)throw Error(response.statusText);
        files.push(new File([await response.blob()],path.split(/[\\\\/]/).pop()));
      }catch(err){De.error("无法读取附件",{description:err.message})}
    }
    await hr(files);
  },`);
  src=replace(src,'wd=async()=>{var g;try{if(!gd)','wd=async(givenPaths)=>{var g;try{if(!gd)');
  src=replace(src,'const P=await j.dialog().open({multiple:!0,filters:[{name:"Documents & Code"',
    'const P=givenPaths||await j.dialog().open({multiple:!0,filters:[{name:"Documents & Code"');
  src=replace(src,'if(!P)return;const D=Array.isArray(P)?P:[P];if(!D.length)return;const F=[];for(const V of D)',
    'if(!P)return;if(!givenPaths)return kd(P);const D=Array.isArray(P)?P:[P];if(!D.length)return;const F=[];for(const V of D)');
  src=replace(src,'Mt=nt||ds||fr,Pd=', 'Mt=nt||ds||fr||gd,Pd=');
  src=replace(src,'if(H.length>0&&nt){const V=new DataTransfer','if(H.length>0){const V=new DataTransfer');
  src=replace(src,'Rd=async g=>{var P,D;if(ds)', 'Rd=async g=>{var P,D;if((nt||gd)&&g.clipboardData?.files?.length&&!Array.from(g.clipboardData.files).some(f=>f.type.startsWith("audio/"))){g.preventDefault();await hr(Array.from(g.clipboardData.files));return}if(ds)');
  return replace(src,'mediaType:B.mimeType??"image/jpeg",url:B.dataUrl','mediaType:B.mimeType??"image/jpeg",url:B.dataUrl,original:B.original');
}
function patchThread(src,replace){
  src=replace(src,'f=m.length?m:g;let h=', 'f=m.length?m.map((item,index)=>({...item,original:r[index].original||g[index]?.original})):g;let h=');
  return replace(src,'const J=_t(e,t,Se,E),Te=',`try{t+=await window.__janRetain(e,[...h,...a.filter(c=>c.type==="original")])}
    catch(err){He(N,a);Pr.getState().setPrompt(n);alert("原件未保存，消息未发送。"+err.message);return}
    const J=_t(e,t,Se,E),Te=`);
}
Object.assign(module.exports,{patchThread,patchPicker});

// Keep Jan history intact. Only the most recent set of visual inputs is
// replayed to the managed model. Earlier originals remain in the chat.
module.exports.visualHistory=function visualHistory(messages){
  const image=p=>p.type==="file"&&p.mediaType?.startsWith("image/");
  const latest=messages.findLastIndex(m=>m.role==="user"&&m.parts?.some(image));
  return messages.map((m,i)=>i>=latest||m.role!=="user"||!m.parts?.some(image)?m:{
    ...m,parts:[...m.parts.filter(p=>!image(p)),{type:"text",text:"[旧图本轮未重新输入，原有视觉说明仅适用于发送当时]"}]
  });
};

// The renderer binds the real Jan thread. No model-provided paths or URLs.
async function originals(thread) {
  if(typeof thread!=="string"||!uuid.test(thread))throw Error("无效会话");
  const dir=path.join(threads,thread,"originals");
  try{await checkDir(dir)}catch(e){if(e.code==="ENOENT")return [];throw e}
  const items=[];
  for(const name of await fs.readdir(dir)){
    if(!name.endsWith(".json")||!uuid.test(name.slice(0,-5)))continue;
    const file=path.join(dir,name);
    const stat=await fs.lstat(file);
    if(!stat.isFile()||stat.nlink!==1||stat.size>4096)continue;
    const info=JSON.parse(await fs.readFile(file,"utf8"));
    if(info.id+".json"!==name||!/^[a-f0-9]{64}$/.test(info.digest)||typeof info.name!=="string")continue;
    items.push({...info,added:stat.birthtimeMs});
  }
  return items.sort((a,b)=>b.added-a.added||a.id.localeCompare(b.id));
}
async function importOriginals(thread,ids,signal){
  if(!Array.isArray(ids)||!ids.length||ids.length>100)throw Error("每批导入 1 至 100 个附件");
  const records=new Map((await originals(thread)).map(item=>[item.id,item]));
  const dest=path.resolve(__dirname,"../Data/agent-workspace/threads",thread);
  await checkDir(dest);
  let left=256*1024**2;
  const results=[];
  for(const id of ids){
    signal.throwIfAborted();
    const item=records.get(id);
    try{
      if(!item)throw Error("当前聊天没有该原件");
      const {digest,name,size}=item;
      if(!Number.isSafeInteger(size)||size<=0||size>left)throw Error("超过单批容量");
      const file=path.join(threads,thread,"originals",digest+".bin");
      const stat=await fs.lstat(file);
      if(!stat.isFile()||stat.size!==size||stat.nlink!==1)throw Error("原件已变化");
      // Keep the extension inert. Distinct contents never overwrite a namesake.
      const relative="input-"+digest.slice(0,20)+".bin";
      const target=path.join(dest,relative);
      await checkDir(dest);
      let reused=false;
      try{
        const prior=await fs.lstat(target);
        if(!prior.isFile()||prior.nlink!==1||prior.size!==size)throw Error("同名目标已存在且不同，未覆盖");
        reused=true;
      }catch(e){if(e.code!=="ENOENT")throw e}
      const checksum=async filename=>{
        const h=crypto.createHash("sha256");
        for await(const chunk of require("node:fs").createReadStream(filename,{signal}))h.update(chunk);
        return h.digest("hex");
      };
      if(!reused){
        left-=size;
        const stage=await fs.mkdtemp(path.resolve(__dirname,"../Data/import-"));
        const tmp=path.join(stage,"copy.bin");
        try{
          const {pipeline}=require("node:stream/promises"),io=require("node:fs");
          await pipeline(io.createReadStream(file),io.createWriteStream(tmp,{flags:"wx"}),{signal});
          if(await checksum(tmp)!==digest)throw Error("原件摘要不一致");
          await checkDir(dest);
          signal.throwIfAborted();
          // Windows rename via Node may replace an existing file. Link exclusively
          // then unlink the private staging name before any tool can use the copy.
          await fs.link(tmp,target);
        }finally{
          await fs.unlink(tmp).catch(()=>{});
          await fs.rmdir(stage).catch(()=>{});
        }
      }
      const after=await fs.lstat(target);
      if(!after.isFile()||after.nlink!==1||after.size!==size||await checksum(target)!==digest)
        throw Error("目标与原件不符，未确认导入");
      results.push({name,source:"聊天原件",path:relative,bytes:size,reused,verified:true});
    }catch(e){
      signal.throwIfAborted();
      results.push({name:item?.name,error:e.code?"文件不可用或路径冲突，未确认导入":e.message});
    }
  }
  return {results};
}
Object.assign(module.exports,{originals,importOriginals});
