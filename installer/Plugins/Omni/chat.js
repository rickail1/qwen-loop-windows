// Called only by the managed local provider's chat transport.
function installOmniChat(call) {
  const pattern = /^(?:\/draw\s+|(?:请|麻烦)?(?:帮我|给我|为我|你能帮我)?(?:画(?:出)?|绘制|生成|创作|制作|做)(?=.{0,80}(?:图片|图像|照片|海报|插画|壁纸|头像|油画|水彩|素描|效果图|幅|张.{0,48}图))|(?:请|帮我|给我)?画(?:一张|张|个|一只|一朵|一座|一条|一辆|一个)|(?:draw|paint|generate (?:an? )?(?:image|picture|photo))\b)/i;
  const modify = /(?:改成|改为|换成|替换|变成|调整|重绘|编辑|虚化|去掉|移除|添加|改色|修改|换个|change|replace|remove)/i;
  window.__omniChat = async (t,done)=>{
    const last=t.messages.at(-1);
    if(last?.role!=="user") return;
    const parts=last.parts||[];
    const text=parts.filter(x=>x.type==="text").map(x=>x.text).join(" ").trim();
    const refs=parts.filter(x=>x.type==="file" && x.mediaType?.startsWith("image/"));
    const previous=t.messages.slice(0,-1).reverse().find(x=>x.role==="assistant")?.parts?.find(x=>x.type==="text")?.text?.match(/Jan\/Data\/Omni\/([a-f0-9-]{36}\.png)/)?.[1];
    const explicit=/^\/draw\s+/i.test(text);
    const advice=!explicit && /怎么|如何|教程|提示词|帮我写|为什么|解释|介绍|步骤|参数是什么意思|能不能|是否|代码|脚本|代码块|流程图代码|how (to|do)|write a prompt/i.test(text);
    const help=/comfy\s*ui|ksampler|采样器|绘图节点|绘图工作流|omni|vae解码|cliploader|vaeloader|unetloader|TextEncodeQwenImage21/i.test(text);
    if(!help && !pattern.test(text) && !(modify.test(text) && (refs.length||previous)))return;
    const status=await call("/qwen/status").catch(()=>null);
    if(!status?.omni)return;
    let answer;
    if(!explicit && (advice || (help && !pattern.test(text) && !refs.length))){
      if(help && status.advanced && !status.drawing){
        const node=Object.keys({LoadImage:1,SaveImage:1,VAELoader:1,UNETLoader:1,CLIPLoader:1,TextEncodeQwenImage21:1}).find(k=>text.toLowerCase().includes(k.toLowerCase()))||"KSampler";
        const doc=await call("/omni/help/"+node).catch(()=>null);
        if(doc?.defaults && /默认值|默认参数|推荐参数|推荐步数|多少步|什么采样器|参数是多少|默认设置/.test(text)){
          answer=doc.defaults;
        }else if(doc?.text){
          const tip="本机 ComfyUI 0.39.0，顶栏 ComfyUI 打开后会暂停聊天，停止后恢复。以下是本机自动附加的 "+node+" 离线参考资料节选：\n"+doc.text+"\n"+doc.defaults+"这些设置已在本机验证。仅根据用户最后的问题提供指导。";
          t.messages=[...t.messages.slice(0,-1),{...last,parts:[{type:"text",text:tip},...parts]}];
        }
      }
      if(!status.drawing && !answer)return;
    }
    const editing=modify.test(text) && (refs.length || (previous && /图|颜色|背景|画面|换成|改成|变成/.test(text)));
    if(!answer && !status.drawing && !pattern.test(text) && !editing) return;
    const id="omni-text";
    return new ReadableStream({
      async start(c) {
        let cancelled=false;
        const abort=()=>{cancelled=true;void call("/omni/cancel",{method:"POST"}).catch(()=>{});};
        const emit=(type,fields={})=>{if(!cancelled)c.enqueue({type,...fields});};
        try {
          emit("start");emit("start-step");emit("text-start",{id});
          const write=delta=>emit("text-delta",{id,delta});
          if(answer){write(answer);return;}
          if(status.drawing)throw Error(status.web?"请先在顶栏停止 ComfyUI，等待 Qwen 恢复后继续。":"请等待当前绘图完成。");
          if(refs.length>1) throw Error("目前一次可编辑一张参考图。");
          let image;
          if(refs.length) {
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
          const size=/横|16[:：]9|landscape/.test(text)?"wide":/竖|9[:：]16|portrait/.test(text)?"tall":"square";
          const result=await call("/omni/run",{method:"POST",body:JSON.stringify({
            prompt:text.replace(/^\/draw\s+/i,""),size,image,previous:!image&&editing?previous:undefined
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
