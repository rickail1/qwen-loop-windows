"use strict";

// Serialized into Jan's checked transport. Capture only this chat's user message.
// Tool arguments cannot supply URLs, files, chat identifiers or output paths.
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
      if(part.type!=="tool-jan_manga_batch"||!part.output?.total)continue;
      const source=part.input?.source;
      if(source==="folder"){batch=[];continue;}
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
      if(result.asset)pending.set(toolCallId,result.asset);
      return result;
    }catch(error){
      if(signal?.aborted)throw error;
      return {error:"未收到本机处理结果，批量任务可用相同来源续译"};
    }
  }
  const sources={};
  if(valid(images)&&images.length>1)sources.images=images;
  let overlap=false;
  if(valid(batch)){
    if(images===used&&batch!==images)sources.resume=batch;
    else if(images!==used&&valid(images)){
      overlap=images.some(url=>batch.includes(url));
      sources.append=batch.concat(images);
    }
  }
  tools.jan_manga_batch={
    description:"将多页漫画作为一批按顺序嵌字汉化（日英转简中）。一次调用共享前页语境和术语，逐页保存到同一输出目录，可续译。folder 仅在用户选择目录方式后打开系统选择器，用户自行点选。聊天里的路径无法授权或用作输入，无需索取。不支持压缩包。"+
      (sources.images?"images 单独处理"+origin+"的 "+images.length+" 张图。":"")+
      (sources.append?"append 仅在用户要接着上批 "+batch.length+" 页时使用，追加"+origin+"的 "+images.length+" 张图。":"")+
      (overlap?"注意：图片与上批有重复，append 会按原顺序保留重复页。未明确要重复时先核对。":"")+
      (sources.resume?"resume 续译上批全部 "+batch.length+" 页。":"")+
      (!Object.keys(sources).length?"用户也可直接发多张图片。":""),
    inputSchema:schema({type:"object",properties:{source:{type:"string",enum:[...Object.keys(sources),"folder"]}},required:["source"],additionalProperties:false}),
    execute:async({source},options)=>{
      if(Object.hasOwn(sources,source))return execute({tool:"manga",images:sources[source]},options);
      if(source!=="folder")return {error:"该来源不可用。仅按当前工具列出的来源选择，不代切目录，不索取本机路径。",available:Object.keys(sources)};
      try{
        const selected=await hub.dialog().open({directory:true,multiple:false,
          title:"选择漫画文件夹 · 按文件名顺序翻译，保存到同级 _中文 目录"});
        const directory=Array.isArray(selected)?selected[0]:selected;
        if(typeof directory!=="string"||!directory)return {cancelled:true};
        return execute({tool:"manga",directory},options);
      }catch{return {error:"无法打开目录选择器，可改为直接发图"}}
    }
  };
  if(!valid(images))return {tools,deliver:stream=>stream};
  // A repeated call in the same turn must not rerun a completed image job.
  const completed=new Map();
  const keyOf=(tool,args)=>JSON.stringify([tool,args.image,args.reference,args.labels,args.masks,args.target]);
  const index={type:"integer",minimum:1,maximum:images.length};
  function add(name,description,options={}) {
    const key="jan_image_"+name.replace("-","_");
    tools[key]={
      description:description+"。"+origin+"共"+images.length+"张图，image从1开始。",
      inputSchema:schema({type:"object",properties:{image:index,...options},required:["image"],additionalProperties:false}),
      execute:async(args,{abortSignal,toolCallId})=>{
        if(!Number.isInteger(args.image)||!images[args.image-1])return {error:"图片序号无效"};
        if(args.reference!=null&&(!Number.isInteger(args.reference)||!images[args.reference-1]))return {error:"参考图序号无效"};
        const body={tool:name,image:images[args.image-1],reference:images[args.reference-1],
                    labels:args.labels,masks:args.masks,target:args.target};
        const id=keyOf(key,args);
        if(completed.has(id))return completed.get(id);
        const result=await execute(body,{abortSignal,toolCallId});
        if(result.asset)completed.set(id,result);
        return result;
      }
    };
  }
  add("manga","仅供单页交付或试译（日英转简中），返回聊天预览，不保留跨页语境。多页一起交付请用 jan_manga_batch");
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
        if(part.input)completed.set(keyOf(part.type.slice(5),part.input),part.output);
      }
    }
  }
  function deliver(stream){
    return stream.pipeThrough(new TransformStream({transform(part,out){
      if(part.type==="text-end"&&pending.size){
        for(const asset of new Set(pending.values())){
          if(!/^[a-f0-9]{32}\.(png|jpg)$/.test(asset))continue;
          const url="http://127.0.0.1:8091/jan/visual/"+asset;
          const link=asset.endsWith(".png")?"![漫画中文译图]("+url+")\n\n[打开原尺寸译图]("+url+")":"[查看标注图]("+url+")";
          out.enqueue({type:"text-delta",id:part.id,delta:"\n\n"+link});
        }
        pending.clear();
      }
      out.enqueue(part);
    }}));
  }
  return {tools,deliver};
}

module.exports = attachmentSession;
