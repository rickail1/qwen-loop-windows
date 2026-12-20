"use strict";

// Serialized into Jan's checked transport. Capture only this chat's user message.
// Bind images to Jan messages. Typed local folders require separate approval.
function attachmentSession(request,schema,hub) {
  const turn=request.messages.findLastIndex(m=>m.role==="user");
  const imagesIn=m=>m?.parts?.filter(p=>p.type==="file"&&p.mediaType?.startsWith("image/")).map(f=>f.url)||[];
  const current=imagesIn(request.messages[turn]);
  // Reconstruct only actual direct batches. Keep the page bytes in Jan history.
  let latest=[],batch=[],used;
  for(const message of request.messages.slice(0,turn)){
    if(message.role==="user"){
      const files=imagesIn(message);
      if(files.length)latest=files;
    }
    if(message.role!=="assistant")continue;
    for(const part of message.parts||[]){
      if(!["tool-jan_translate_manga","tool-jan_manga_batch"].includes(part.type)||!part.output?.total)continue;
      const source=part.input?.source;
      if(["folder","directory","picker"].includes(source)){batch=[];continue;}
      if(source!=="images"&&source!=="append")continue;
      const pages=source==="append"?batch.concat(latest):latest;
      batch=pages.length===part.output.total?pages:[];
      used=latest;
    }
  }
  const images=current.length?current:latest;
  const origin=current.length?"本条消息":"同聊天最近的图片消息（仅在用户承接该任务时使用）";
  const valid=urls=>urls.length&&urls.every(url=>/^data:image\/(jpeg|png|webp);base64,/.test(url));
  const tools={};
  const pending=new Map();
  async function execute(body,{abortSignal,toolCallId}){
    const signal=abortSignal||request.abortSignal;
    try{
      const r=await fetch("http://127.0.0.1:8091/jan/attachment",{
        method:"POST",body:JSON.stringify(body),signal,cache:"no-store"});
      const result=await r.json();
      if(!r.ok||result.error)return {error:result.error||"处理失败"};
      if(body.tool==="manga"&&body.image&&!/^[a-f0-9]{32}\.png$/.test(result.asset))
        return {error:"没有收到可显示的译图，无法确认本页已完成。"};
      if(result.asset)pending.set(toolCallId,result.asset);
      return result;
    }catch(error){
      if(signal?.aborted)throw error;
      return {error:"未收到本机处理结果，无法确认是否完成。"};
    }
  }
  const sources=Object.create(null);
  if(valid(images))sources.images=images;
  let overlap=false;
  if(valid(batch)){
    if(images===used&&batch!==images)sources.resume=batch;
    else if(images!==used&&valid(images)){
      overlap=images.some(url=>batch.includes(url));
      sources.append=batch.concat(images);
    }
  }
  // The model can propose only a path present in the current user's text.
  // Display the exact scope even if Jan remembers a general tool grant.
  function approveDirectory(path,signal){
    return new Promise(resolve=>{
      if(signal?.aborted)return resolve(false);
      const box=document.createElement("dialog");
      box.className="m-auto max-w-lg rounded-xl border bg-background text-foreground p-5 shadow-xl backdrop:bg-black/40";
      const info=document.createElement("p");
      info.style.cssText="white-space:pre-wrap;overflow-wrap:anywhere;max-height:55vh;overflow:auto";
      info.textContent="翻译这个文件夹里的图片？\n\n读取："+path+"\n保存："+path+"_中文\n\n只处理本层 PNG、JPEG、WebP，保留原图。";
      const no=document.createElement("button"),yes=document.createElement("button");
      no.textContent="取消";yes.textContent="允许本次翻译";
      yes.className="ml-6 mt-4 rounded bg-primary text-primary-foreground px-3 py-2";
      const cancel=()=>finish(false);
      function finish(ok){
        signal?.removeEventListener("abort",cancel);
        box.remove();
        resolve(ok);
      }
      no.onclick=cancel;box.oncancel=cancel;
      yes.onclick=event=>{if(event.isTrusted)finish(true)};
      box.append(info,no,yes);
      document.body.append(box);
      signal?.addEventListener("abort",cancel,{once:true});
      try{box.showModal()}catch{cancel()}
    });
  }
  const text=request.messages[turn]?.parts?.filter(p=>p.type==="text").map(p=>p.text).join("\n")||"";
  tools.jan_translate_manga={
    description:"翻译日文或英文漫画并把简体中文嵌回原图。可发一张或多张图片，也可直接发本机文件夹路径或自行选文件夹。单页返回聊天预览，多页按顺序保存，可续译。"+
      (sources.images?origin+"有 "+images.length+" 张可直接翻译。":"当前无可用聊天图片。")+
      (sources.append?"可追加到上批 "+batch.length+" 页。":"")+
      (overlap?"追加会保留重复页。":"")+
      (sources.resume?"可继续上批 "+batch.length+" 页。":""),
    inputSchema:schema({type:"object",properties:{
      source:{type:"string",enum:["images","directory","picker","append","resume"],
        description:"images 聊天图片，directory 用户发来的文件夹路径，picker 用户要求手选目录，append 追加图片，resume 续译上批。"},
      page:{type:"integer",minimum:1,description:"仅在 images 中选指定一页时填写，从 1 开始；省略处理全部。"},
      directory:{type:"string",description:"仅 directory 填写当前用户消息中的完整本机目录路径。"}
    },required:["source"],additionalProperties:false}),
    execute:async({source,page,directory},options)=>{
      const signal=options.abortSignal||request.abortSignal;
      signal?.throwIfAborted();
      if(page!=null&&source!=="images")return {error:"指定页码仅适用于聊天图片。"};
      if(source==="directory"){
        if(typeof directory!=="string"||!directory||!text.includes(directory))
          return {error:"需要用户在本条消息提供完整文件夹路径。"};
        const path=directory.replaceAll("/","\\").replace(/\\+$/,"");
        if(!/^[a-z]:\\/i.test(path)||path.length>1024||path.slice(3).split("\\").some(
          part=>!part||/[. ]$|[<>:"|?*\x00-\x1f\u202a-\u202e\u2066-\u2069]/.test(part)))
          return {error:"请提供本机盘符下的普通文件夹。"};
        if(!await approveDirectory(path,signal))return {cancelled:true};
        signal?.throwIfAborted();
        return execute({tool:"manga",directory:path},options);
      }
      if(source==="images"&&sources.images&&(page!=null||images.length===1))
        return singlePage({image:page??1},options);
      if(Object.hasOwn(sources,source))return execute({tool:"manga",images:sources[source]},options);
      if(source!=="picker"||current.length||directory)
        return {error:"未执行翻译。请核对来源，手选目录需单独请求。",available:Object.keys(sources)};
      try{
        const selected=await hub.dialog().open({directory:true,multiple:false,
          title:"选择漫画文件夹 · 按文件名顺序翻译，保存到同级 _中文 目录"});
        const chosen=Array.isArray(selected)?selected[0]:selected;
        if(typeof chosen!=="string"||!chosen||signal?.aborted)return {cancelled:true};
        return execute({tool:"manga",directory:chosen},options);
      }catch{return {error:"无法打开目录选择器，可直接发图片或本机目录路径。"}}
    }
  };
  if(!valid(images))return {tools,deliver:stream=>stream};
  // A repeated call in the same turn must not rerun a completed image job.
  const completed=new Map();
  const inFlight=new Map();
  const keyOf=(tool,args)=>JSON.stringify([tool,args.image,args.reference,args.labels,args.masks,args.target]);
  const index={type:"integer",minimum:1,maximum:images.length};
  function handler(name,key){
    return async(args,{abortSignal,toolCallId})=>{
      if(!Number.isInteger(args.image)||!images[args.image-1])return {error:"图片序号无效"};
      if(args.reference!=null&&(!Number.isInteger(args.reference)||!images[args.reference-1]))return {error:"参考图序号无效"};
      const body={tool:name,image:images[args.image-1],reference:images[args.reference-1],
                  labels:args.labels,masks:args.masks,target:args.target};
      const id=keyOf(key,args);
      if(completed.has(id))return completed.get(id);
      if(inFlight.has(id))return inFlight.get(id);
      const task=execute(body,{abortSignal,toolCallId});
      if(name==="manga")inFlight.set(id,task);
      try{
        const result=await task;
        if(result.asset)completed.set(id,result);
        return result;
      }finally{inFlight.delete(id)}
    };
  }
  const singlePage=handler("manga","jan_translate_manga");
  function add(name,description,options={}) {
    const key="jan_image_"+name.replace("-","_");
    tools[key]={
      description:description+"。"+origin+"共"+images.length+"张图，image从1开始。",
      inputSchema:schema({type:"object",properties:{image:index,...options},required:["image"],additionalProperties:false}),
      execute:handler(name,key)
    };
  }
  add("paddleocr","提取图片文字");
  add("pp-structure","提取表格和版面");
  add("dave","密集重复物体计数与标注，target描述目标，候选数量不等于确切数量",{target:{type:"string"}});
  add("yoloe","检测、计数并标注物体，labels用简短英文类别，masks为轮廓，reference为参考图序号",{
    labels:{type:"array",items:{type:"string"},maxItems:8},masks:{type:"boolean"},
    ...(images.length>1?{reference:index}:{})});
  // Jan re-enters sendMessages on tool replay. Only collect results after this user turn.
  for(const message of request.messages.slice(turn+1)){
    if(message.role!=="assistant")continue;
    for(const part of message.parts||[]){
      if(part.type==="text"&&part.text?.includes("/jan/visual/"))pending.clear();
      if(part.type?.startsWith("tool-")&&Object.hasOwn(tools,part.type.slice(5))&&part.toolCallId&&part.output?.asset){
        pending.set(part.toolCallId,part.output.asset);
        if(part.type==="tool-jan_translate_manga"&&part.input?.source==="images")
          completed.set(keyOf("jan_translate_manga",{image:part.input.page??1}),part.output);
        else if(part.input)completed.set(keyOf(part.type.slice(5),part.input),part.output);
      }
    }
  }
  function deliver(stream){
    return stream.pipeThrough(new TransformStream({transform(part,out){
      if(pending.size&&["text-end","finish-step","finish"].includes(part.type)){
        const standalone=part.type!=="text-end";
        const id=standalone?"preview-"+pending.keys().next().value:part.id;
        if(standalone)out.enqueue({type:"text-start",id});
        for(const asset of new Set(pending.values())){
          if(!/^[a-f0-9]{32}\.(png|jpg)$/.test(asset))continue;
          const url="http://127.0.0.1:8091/jan/visual/"+asset;
          const link=asset.endsWith(".png")?"![漫画中文译图]("+url+")\n\n[打开原尺寸译图]("+url+")":"[查看标注图]("+url+")";
          out.enqueue({type:"text-delta",id,delta:"\n\n"+link});
        }
        if(standalone)out.enqueue({type:"text-end",id});
        pending.clear();
      }
      out.enqueue(part);
    }}));
  }
  return {tools,deliver};
}

module.exports = attachmentSession;
