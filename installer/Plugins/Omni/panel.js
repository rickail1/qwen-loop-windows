function mountOmni(control, action, call) {
  const open = action.cloneNode(false);
  open.id = "jan-omni";
  open.textContent = "绘图";
  open.hidden = true;
  control.append(open);
  const dialog = document.createElement("dialog");
  dialog.id = "omni-studio";
  dialog.style.cssText = "margin:auto;padding:22px;border-radius:16px;width:min(480px,94vw);max-height:90vh;overflow:auto;background:var(--background,#fff);color:var(--foreground,#222);box-shadow:0 16px 72px #0004";
  dialog.innerHTML = `<style>
    #omni-studio::backdrop{background:#10182866}
    #omni-studio form{display:grid;gap:14px;font:14px/1.5 system-ui}
    #omni-studio header,#omni-studio footer{display:flex;align-items:center;justify-content:space-between;gap:10px}
    #omni-studio :is(textarea,button,select){border:1px solid #8886;border-radius:9px;padding:7px 12px}
    #omni-studio button{cursor:pointer} #omni-studio button:disabled{opacity:.55;cursor:wait}
    #omni-studio button[type=submit]{background:#15795e;color:white}
    #omni-studio small{opacity:.78} #omni-studio img{max-height:42vh;max-width:100%;margin:auto;border-radius:8px}
    #omni-studio input{display:block;width:100%} #omni-studio input::file-selector-button{cursor:pointer;margin-right:8px}
    #omni-studio output{overflow-wrap:anywhere}
  </style><form>
    <header><strong style="font-size:18px">本地绘图</strong><button type="button" aria-label="关闭">×</button></header>
    <textarea aria-label="画面描述" placeholder="描述画面，或选择参考图并说明要修改的地方…" rows="4" required maxlength="1500"></textarea>
    <label>参考图（可选，最大 12 MB）<input type="file" accept="image/png,image/jpeg,image/webp"></label>
    <footer><select aria-label="画幅"><option value="square">方形 · 1024 × 1024</option><option value="wide">横向 · 1344 × 768</option><option value="tall">纵向 · 768 × 1344</option></select>
    <button type="reset">清空</button><button type="submit">生成</button></footer>
    <small>仅限非商业研究与评估。绘图期间暂停 Qwen，结束后恢复。编辑沿用参考图比例。</small>
    <output role="status"></output><button type="button" hidden>取消生成</button>
    <img hidden alt="本次绘图结果">
  </form>`;
  const form = dialog.querySelector("form");
  const [close,reset,send,cancel] = form.querySelectorAll("button");
  const [prompt,file,size,out,img] = form.querySelectorAll("textarea,input,select,output,img");
  open.onclick = ()=>{document.body.append(dialog);dialog.showModal();};
  close.onclick = ()=>dialog.close();
  file.onchange = ()=>{size.disabled=!!file.files.length;};
  form.onreset = ()=>{img.hidden=true;img.removeAttribute("src");out.textContent="";size.disabled=false;};
  cancel.onclick = ()=>call("/omni/cancel",{method:"POST"}).catch(e=>out.textContent=e.message);
  form.onsubmit = async event=>{
    event.preventDefault();
    if(send.disabled || !prompt.value.trim()) return;
    const ref = file.files[0];
    if(ref && ref.size>12*1024**2){out.textContent="参考图超过 12 MB。";return;}
    send.disabled=reset.disabled=prompt.disabled=file.disabled=size.disabled=true;
    out.textContent="正在准备模型并绘图，请稍候…";
    img.hidden=true;
    try {
      let image;
      if(ref) image=await new Promise((resolve,reject)=>{
        const reader=new FileReader();
        reader.onload=()=>resolve(reader.result.split(",")[1]);
        reader.onerror=()=>reject(Error("无法读取参考图。"));
        reader.readAsDataURL(ref);
      });
      cancel.hidden=false;
      const result=await call("/omni/run",{method:"POST",body:JSON.stringify({prompt:prompt.value,image,size:size.value,preview:true})});
      img.src="data:image/png;base64,"+result.image;
      img.hidden=false;
      out.textContent="已保存至 Jan/Data/Omni/"+result.name;
    } catch(e){out.textContent=e.message;}
    finally {
      cancel.hidden=true;
      send.disabled=reset.disabled=prompt.disabled=file.disabled=false;
      file.onchange();
    }
  };
  const web=action.cloneNode(false);
  web.id="jan-comfy";
  control.append(web);
  web.onclick=async()=>{
    try {
      const stop=web.dataset.web;
      await call(stop?"/omni/cancel":"/omni/web",{method:"POST"});
    } catch(e){out.textContent=e.message;open.click();}
  };
  return status=>{
    open.hidden=!status.omni;
    web.hidden=!status.advanced;
    web.dataset.web=status.web||"";
    web.textContent=status.web==="loading"?"取消启动":status.web?"停止 ComfyUI":"ComfyUI";
    web.title="高级绘图 · 暂停聊天模型，打开本机网页。完成后点击停止以恢复聊天。";
    open.disabled=!!status.drawing;
    open.textContent=status.drawing&&!status.web?"绘图中…":"绘图";
    web.disabled=!!status.drawing&&!status.web;
  };
}
