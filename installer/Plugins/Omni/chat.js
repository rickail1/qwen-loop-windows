// Called only by the managed local provider's chat transport.
function installOmniChat(call) {
  // Drawing unloads the model. Hand off after the tool stream closes so Jan
  // can deliver the saved file without replaying references into a fresh engine.
  const tickets=new Map();
  window.__omniTools=async (t,schema)=>{
    const state=await call("/qwen/status").catch(()=>null);
    if(!state?.omni||state.drawing)return {};
    const user=t.messages.findLast(m=>m.role==="user");
    const tools={};
    if(state.advanced){
      const nodes=["KSampler","CLIPLoader","VAELoader","UNETLoader","SaveImage","LoadImage","TextEncodeQwenImage21"];
      tools.omni_help={
        description:"查询本地 ComfyUI 工作流实测参数和节点离线资料，不执行绘图。",
        inputSchema:schema({type:"object",properties:{node:{type:"string",enum:nodes}},required:["node"],additionalProperties:false}),
        execute:({node})=>nodes.includes(node)?call("/omni/help/"+node):{error:"节点不可用"}
      };
    }
    if(user?.id)tools.omni_draw={
      description:"本机绘图或编辑，执行时暂时停止聊天模型。仅在用户明确要生成或编辑图片时调用。涉及其他任务时先协商。source 选择新图、当前附件或同聊天上一张绘图。此工具直接交付，请单独调用。",
      inputSchema:schema({type:"object",properties:{prompt:{type:"string",maxLength:1500},
        size:{type:"string",enum:["square","wide","tall"]},source:{type:"string",enum:["new","attachment","previous"]}},
        required:["prompt","size","source"],additionalProperties:false}),
      execute:async(args,{toolCallId})=>{
        for(const [id,item] of tickets)if(item.expires<Date.now())tickets.delete(id);
        if(t.abortSignal?.aborted||tickets.size>=8)return {error:"绘图交接不可用"};
        const ticket=crypto.randomUUID();
        tickets.set(ticket,{user:user.id,toolCallId,args,expires:Date.now()+60000});
        return {ticket};
      }
    };
    return tools;
  };
  window.__omniChat = async (t,done)=>{
    const last=t.messages.at(-1);
    const user=t.messages.findLast(m=>m.role==="user");
    const parts=user?.parts||[];
    const text=parts.filter(x=>x.type==="text").map(x=>x.text).join(" ").trim();
    const explicit=last===user&&/^\/draw\s+/i.test(text);
    const part=last?.role==="assistant"&&last.parts?.find(p=>p.type==="tool-omni_draw"&&tickets.has(p.output?.ticket));
    const issued=part&&tickets.get(part.output.ticket);
    if(!explicit&&(!issued||issued.user!==user?.id||issued.toolCallId!==part.toolCallId||issued.expires<Date.now()))return;
    if(issued)tickets.delete(part.output.ticket);
    const refs=parts.filter(x=>x.type==="file"&&x.mediaType?.startsWith("image/"));
    const {prompt,size,source}=issued?.args||{prompt:text.replace(/^\/draw\s+/i,""),size:/横|16[:：]9|landscape/.test(text)?"wide":/竖|9[:：]16|portrait/.test(text)?"tall":"square",source:refs.length?"attachment":"new"};
    const previous=source==="previous"&&t.messages.slice(0,t.messages.indexOf(user)).reverse()
      .filter(x=>x.role==="assistant").flatMap(x=>x.parts||[]).map(x=>x.text?.match(/Jan\/Data\/Omni\/([a-f0-9-]{36}\.png)/)?.[1]).find(Boolean);
    const id="omni-text";
    return new ReadableStream({
      async start(c) {
        let cancelled=false;
        const abort=()=>{cancelled=true;void call("/omni/cancel",{method:"POST"}).catch(()=>{});};
        const emit=(type,fields={})=>{if(!cancelled)c.enqueue({type,...fields});};
        try {
          emit("start");emit("start-step");emit("text-start",{id});
          const write=delta=>emit("text-delta",{id,delta});
          if(source==="attachment"&&refs.length!==1)throw Error("编辑需要一张参考图。");
          if(source==="previous"&&!previous)throw Error("本聊天没有可用的上一张绘图。");
          let image;
          if(source==="attachment") {
            const url=refs[0].url;
            if(!/^(data:image\/|blob:|http:\/\/asset\.localhost\/|asset:)/.test(url)) throw Error("请选择本地图片。");
            const blob=await (await fetch(url)).blob();
            if(blob.size>12*1024**2) throw Error("参考图超过 12 MB。");
            image=await new Promise((ok,fail)=>{
              const reader=new FileReader();
              reader.onload=()=>ok(reader.result.split(",")[1]);
              reader.onerror=()=>fail(Error("参考图读取失败。"));
              reader.readAsDataURL(blob);
            });
          }
          if(t.abortSignal?.aborted) return;
          t.abortSignal?.addEventListener("abort",abort,{once:true});
          write("本地绘图\n\n");
          const result=await call("/omni/run",{method:"POST",body:JSON.stringify({
            prompt,size,image,previous:previous||undefined
          })});
          write("已保存到 `Jan/Data/Omni/"+result.name+"`");
        } catch(e) {
          emit("text-delta",{id,delta:e.message});
        } finally {
          t.abortSignal?.removeEventListener("abort",abort);
          done();
          if(!cancelled){emit("text-end",{id});emit("finish-step");emit("finish",{finishReason:"stop"});c.close();}
        }
      }
    });
  };
  async function display(){
    for(const code of document.querySelectorAll("code:not([data-omni])")){
      const name=code.textContent.trim().match(/^Jan\/Data\/Omni\/([a-f0-9-]{36}\.png)$/)?.[1];
      if(!name) continue;
      code.dataset.omni="1";
      try{
        const result=await call("/omni/image/"+name);
        const img=document.createElement("img");
        img.alt="本地绘图";img.src="data:image/png;base64,"+result.image;
        img.style.cssText="display:block;max-width:100%;max-height:65vh;object-fit:contain;border-radius:12px;margin:10px 0;cursor:zoom-in";
        img.onclick=()=>{img.style.maxHeight=img.style.maxHeight?"":"65vh";};
        code.before(img);
      }catch{}
    }
  }
  setInterval(display,1200);
}
