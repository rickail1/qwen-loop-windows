"use strict";

function permissions() {
  const key="qwen.execution.v1", listeners=new Set(), grants=new Map();
  let full=false, revision=0;
  try { full=localStorage.getItem(key)==="full"; } catch {}
  function change(next, remember) {
    full=next;
    revision++;
    grants.clear();
    try {
      if(next && remember)localStorage.setItem(key,"full");
      else localStorage.removeItem(key);
    } catch { alert("无法保存权限选择，请检查应用存储。"); }
    listeners.forEach(fn=>fn());
  }
  async function run(thread, scope, signal, ask, execute) {
    for (;;) {
      signal.throwIfAborted();
      const before=revision;
      if(!full && !grants.get(thread)?.has(scope)){
        const choice=await ask();
        signal.throwIfAborted();
        if(choice!=="once" && choice!=="thread")throw Error("用户拒绝了本次操作，未执行。尊重此决定，未经用户重新授权不要重复申请或绕行。");
        if(before!==revision)continue;
        if(choice==="thread"){
          if(!grants.has(thread))grants.set(thread,new Set());
          grants.get(thread).add(scope);
        }
      }
      return execute(()=>{
        signal.throwIfAborted();
        if(revision!==before)throw Error("权限已变化，请重新申请");
      });
    }
  }
  return Object.freeze({run,change,current:()=>full,
    subscribe(fn){listeners.add(fn);return ()=>listeners.delete(fn)}});
}

function QwenPermissionPicker(){
  const gate=window.__qwenExecution;
  const full=p.useSyncExternalStore(gate.subscribe,gate.current);
  const ref=p.useRef(null);
  return l.jsxs("span",{className:"inline-flex items-center",children:[
    l.jsx("select",{"aria-label":"计算机执行权限",value:full?"full":"ask",
      className:"text-xs bg-transparent rounded p-1 cursor-pointer",
      onChange:event=>{
        if(event.target.value==="ask")gate.change(false,false);
        else {ref.current.querySelector("input").checked=false;ref.current.showModal()}
      },children:[l.jsx("option",{value:"ask",children:"请求批准"}),l.jsx("option",{value:"full",children:"完全访问"})]}),
    l.jsxs("dialog",{ref,className:"m-auto max-w-sm rounded-xl border bg-background text-foreground p-5 shadow-xl backdrop:bg-black/40",
      children:[l.jsx("strong",{children:"启用完全访问？"}),
        l.jsx("p",{className:"my-3 text-sm",children:"助手可以在当前账户权限内运行命令和处理文件，无需逐次确认。不会获得管理员权限。"}),
        l.jsxs("label",{className:"text-sm",children:[l.jsx("input",{type:"checkbox"})," 记住选择，下次启动仍使用完全访问"]}),
        l.jsxs("div",{className:"mt-4 flex justify-end gap-4",children:[
          l.jsx("button",{type:"button",onClick:()=>ref.current.close(),children:"取消"}),
          l.jsx("button",{type:"button",className:"rounded bg-primary text-primary-foreground px-3 py-1",
            onClick:()=>{gate.change(true,ref.current.querySelector("input").checked);ref.current.close()},children:"启用"})]})]})]});
}

// Use Jan's approval card without inheriting global MCP grants.
function askShell(store,id,thread,signal,tool='shell'){
  return new Promise(resolve=>{
    if(Object.hasOwn(store.getState().pending,id))return resolve(false);
    const stop=()=>store.getState().resolveApproval(id,"deny");
    signal.addEventListener("abort",stop,{once:true});
    store.setState(state=>({pending:{...state.pending,[id]:{
      toolCallId:id,threadId:thread,toolName:tool,execution:true,
      resolve(choice){signal.removeEventListener("abort",stop);resolve(choice)}
    }}}));
  });
}

function patchThread(source,replace){
  // Only our event-bound handler can skip the ordinary plugin prompt.
  for(const [event,needle] of [["p","const ue=Ns(I)?"],["t","!Ns(t.toolName)&&!_s"]]){
    const bound='["run_python","save_public_files","deliver_files","import_attachments","web_material"].includes('+event+'.toolName)&&'+event+'[Symbol.for("jan.qwen.execute")]';
    source=replace(source,needle,event==="p"?"const ue=("+bound+")||Ns(I)?":"!("+bound+")&&!Ns(t.toolName)&&!_s");
  }
  return replace(source,'const ae=await Sr(I,p.input,e)',
    'const ae=I==="shell"?await window.__qwenExecution.run(e,"scratch",AbortSignal.any([K,w]),()=>('+askShell.toString()+')(We,p.toolCallId,e,AbortSignal.any([K,w])),()=>{if(!vr.getState().shellEnabled)throw Error("命令执行已关闭");return Sr(I,p.input,e)}).catch(err=>{if(err.name==="AbortError")throw err;return {error:err.message||String(err)}}):await Sr(I,p.input,e)');
}
function patchTransport(source,replace){
  source=replace(source,'if(!r)return;const a=mt.getState();o==="allow-thread"?',
    'if(!r)return;if(r.execution){e(i=>{const l={...i.pending};delete l[s];return {pending:l}});r.resolve(o==="allow-thread"?"thread":o==="allow-once"?"once":false);return}const a=mt.getState();o==="allow-thread"?');
  source=replace(source,'children:e("tools:toolApproval.needsApproval")','children:s.execution?(s.toolName==="web_material"?"访问本聊天网页资料 · 下载仅到当前工作区":s.toolName==="import_attachments"?"导入所列聊天原件 · 当前会话临时文件夹":s.toolName==="deliver_files"?"导出当前会话文件 · 桌面新文件夹":s.toolName==="save_public_files"?"下载公开文件 · 桌面新文件夹（整批）":"运行命令 · 当前会话临时文件夹（无网络）"):e("tools:toolApproval.needsApproval")');
  return replace(source,'n.jsx(z,{size:"sm",autoFocus:!0,onClick:()=>o(t,"allow-always")','!s.execution&&n.jsx(z,{size:"sm",autoFocus:!0,onClick:()=>o(t,"allow-always")');
}
function patchPicker(source,replace){
  return replace(source,'Ke&&ts&&((Io=', '!Se&&l.jsx(QwenPermissionPicker,{}),Ke&&ts&&((Io=')+
    '\n;window.__qwenExecution??=('+permissions.toString()+')();\n'+QwenPermissionPicker.toString()+'\n';
}
function deliveryHandler(){
  return 'if(runLocal&&["run_python","save_public_files","deliver_files","import_attachments","web_material"].includes(I)){const signal=AbortSignal.any([K,w]);'+
    'try{return {content:await window.__qwenExecution.run(e,I==="run_python"?"scratch":JSON.stringify([I,p.input,runLocal.scope?.(p.input)]),signal,'+
    '()=>('+askShell.toString()+')(We,p.toolCallId,e,signal,I),check=>{const verify=()=>{check();if(!vr.getState().shellEnabled)throw Error("命令执行已关闭")};verify();return runLocal(p.input,{abortSignal:signal,thread:e,verify,shell:Sr,watch:stop=>vr.subscribe(state=>{if(!state.shellEnabled)stop()})})})}}'+
    'catch(err){if(err.name==="AbortError")throw err;return {error:err.message||String(err)}}}';
}
async function runPython({code},{abortSignal,thread,verify,shell}){
  const invoke=(name,args)=>window.__TAURI_INTERNALS__.invoke("plugin:agent-tools|"+name,{threadId:thread,dataFolder:"",...args});
  await invoke("thread_workspace_path",{});
  verify();
  await window.__qwenPreparePython(thread,abortSignal);
  verify();
  const script="task-"+crypto.randomUUID()+".py";
  const written=await invoke("execute_tool",{name:"write",args:{path:script,content:code}});
  if(written.isError)throw Error(written.content);
  verify();
  const result=await shell("shell",{command:"./.jan-python/python.exe -I -B -X utf8 "+script},thread);
  if(result.error)throw Error(result.error);
  return result.content;
}
module.exports={runPython,permissions,patchThread,patchTransport,patchPicker,deliveryHandler};

