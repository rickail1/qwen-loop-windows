"use strict";
const http = require("node:http");
const fs = require("node:fs");
const fsp = require("node:fs/promises");
const path = require("node:path");
const crypto = require("node:crypto");
const {spawn} = require("node:child_process");
const readline = require("node:readline");
const {modelStatus, requestModel, closeSession, showJan, report} = require("./session.cjs");
const {assets:providerAssets, patchProvider, thread, loadThread} = require("./qwen-provider.cjs");
const {pdfMode} = require("./tool-inventory.cjs");
const {checkUiBuild} = require("./check-ui-build.cjs");

const jan = path.resolve(__dirname, "..");
const root = path.resolve(jan, "..");
const {chromium} = require(path.join(root, "Plugins/QwenWeb/node_modules/playwright-core"));
const python = path.join(root, "strata/control-0.2.29/python/python.exe");
const worker = path.join(__dirname, "worker.py");
const scratch = path.join(__dirname, "jobs");
const imports = path.join(jan, "Data", "DroppedDocuments");
const pickerSource = fs.readFileSync(path.join(__dirname,"assets","DropdownModelProvider-BLNp8Lyp.js"),"utf8");
const installOptions = JSON.parse(fs.readFileSync(path.join(__dirname,"../../setup/install-options.json"),"utf8"));
const documentTypes = JSON.parse(pickerSource.match(/name:"Documents & Code",extensions:(\[[^\]]+\])/)[1]);
const origin = "http://tauri.localhost";
const port = Number(process.env.QWEN_JAN_DEBUG_PORT || 19093);
const key = crypto.randomBytes(32).toString("hex");
const jobs = new Map();
let app;
let browser;
let shutdown;
let uiCompatible;

async function cleanJob(id) {
  const job = jobs.get(id);
  if (!job) return;
  jobs.delete(id);
  if (job.child && !job.child.killed && job.child.exitCode == null) job.child.kill();
  const entries = await fsp.readdir(job.directory).catch(() => []);
  for (const name of entries) {
    if (/^(input\.pdf|page-\d{1,3}\.pdf|ocr\.log)$/.test(name)) {
      await fsp.unlink(path.join(job.directory, name)).catch(() => {});
    }
  }
  await fsp.rmdir(job.directory).catch(() => {});
}

function json(res, status, value) {
  res.writeHead(status, {"Content-Type": "application/json; charset=utf-8", "Cache-Control":"no-store"});
  res.end(JSON.stringify(value));
}

async function body(req, limit = 20 * 1024 ** 2) {
  let length = 0;
  const chunks = [];
  for await (const chunk of req) {
    length += chunk.length;
    if (length > limit) throw new Error("附件超过本地处理的文件大小限制。");
    chunks.push(chunk);
  }
  return Buffer.concat(chunks);
}

const omniDir=path.join(root,"Plugins/Omni");
const omni=require(path.join(omniDir,"omni.cjs"))({root,modelStatus,requestModel});
const docs=path.join(omniDir,"env/Lib/site-packages/comfyui_embedded_docs/docs");
const omniUi=["chat.js","panel.js"].map(f=>fs.readFileSync(path.join(omniDir,f),"utf8")).join("\n");
const server = http.createServer(async (req,res) => {
  if (req.headers.origin !== origin || req.socket.remoteAddress !== "127.0.0.1") {
    return json(res,403,{error:"仅限 Jan 本机附件入口。"});
  }
  res.setHeader("Access-Control-Allow-Origin",origin);
  res.setHeader("Access-Control-Allow-Methods","GET, POST, OPTIONS");
  res.setHeader("Access-Control-Allow-Headers","Content-Type, X-Jan-Pdf-Key");
  res.setHeader("Access-Control-Allow-Private-Network","true");
  if (req.method === "OPTIONS") {
    res.writeHead(204);
    return res.end();
  }
  if (req.headers["x-jan-pdf-key"] !== key) return json(res,403,{error:"本机 PDF 接口会话已失效。"});
  try {
    if(req.url==="/prepare-python" && req.method==="POST"){
      const id=(await body(req,64)).toString();
      if(!/^[0-9a-f-]{36}$/.test(id))throw Error("无法识别当前会话");
      const dir=path.join(jan,"Data","agent-workspace","threads",id);
      if((await fsp.realpath(dir)).toLowerCase()!==dir.toLowerCase())throw Error("工作目录已改变");
      const runtime=path.join(dir,".jan-python");
      if(!fs.existsSync(runtime)){
        // Never install through paths writable by the sandbox. Publish atomically.
        const stage=await fsp.mkdtemp(path.join(__dirname,"python-stage-"));
        try{
          const dest=path.join(stage,"runtime");
          await require("node:util").promisify(require("node:child_process").execFile)(
            python,["-I",path.join(__dirname,"sandbox_python.py"),dest],{windowsHide:true,timeout:60000});
          if(res.destroyed)return;
          await fsp.rename(dest,runtime);
        } finally {await fsp.rm(stage,{recursive:true,force:true})}
      }
      return json(res,200,{ready:true});
    }
    if(req.url==="/public-files" && req.method==="POST"){
      const input=await body(req,512*1024);
      if(res.destroyed)return;
      const child=spawn(python,["-I",path.join(__dirname,"public_files.py")],
        {windowsHide:true,timeout:300000,stdio:["pipe","pipe","ignore"]});
      res.writeHead(200,{"Content-Type":"application/x-ndjson","Cache-Control":"no-store"});
      child.stdout.pipe(res,{end:false});
      const finish=code=>{
        if(!res.writableEnded)res.end(code===0?"":JSON.stringify({error:"文件处理已停止或超时"})+"\n");
      };
      child.once("error",()=>finish(1));
      child.once("close",finish);
      res.once("close",()=>{if(child.exitCode===null)child.kill()});
      child.stdin.on("error",()=>finish(1));
      child.stdin.end(input);
      return;
    }
    const visual=/^\/visual\/([a-f0-9]{32}\.png)$/.exec(req.url);
    if(visual && req.method==="GET"){
      const bytes=await fsp.readFile(path.join(jan,"VisualResults",visual[1]));
      return json(res,200,{image:bytes.toString("base64")});
    }
    if (req.url === "/qwen/status" && req.method === "GET") {
      return json(res,200,{...await modelStatus(),omni:omni.enabled(),advanced:omni.advanced()&&fs.existsSync(docs),drawing:omni.busy(),web:omni.web()});
    }
    if(req.url.startsWith("/omni/")){
      if(process.argv.includes("--attach")) throw Error("请通过正常启动入口使用绘图。");
      const img=/^\/omni\/image\/([a-f0-9-]{36}\.png)$/.exec(req.url);
      if(img && req.method==="GET")return json(res,200,{image:omni.image(img[1])});
      const help=/^\/omni\/help\/(KSampler|CLIPLoader|VAELoader|UNETLoader|SaveImage|LoadImage|TextEncodeQwenImage21)$/.exec(req.url);
      if(help && req.method==="GET"){
        const base=path.join(docs,help[1]);
        const file=["zh.md","en.md"].map(f=>path.join(base,f)).find(f=>fs.existsSync(f));
        const graph=JSON.parse(fs.readFileSync(path.join(omniDir,"Omni.json"),"utf8"));
        const sampler=Object.values(graph).find(n=>n.class_type==="KSampler").inputs;
        const defaults="随附的 Omni 工作流使用 "+sampler.steps+" 步、CFG "+sampler.cfg+"、采样器 "+sampler.sampler_name+"、调度器 "+sampler.scheduler+"。";
        return json(res,200,{defaults,text:file?fs.readFileSync(file,"utf8").slice(0,1800):""});
      }
      if(req.method!=="POST")throw Error("仅支持本地绘图请求。");
      if(req.url==="/omni/cancel"){omni.cancel();return json(res,200,{});}
      if(req.url==="/omni/run")return json(res,200,await omni.run(JSON.parse((await body(req)).toString("utf8"))));
      if(req.url==="/omni/web"){await omni.run({prompt:"web",size:"square"},true);return json(res,200,{});}
    }
    if (["/qwen/start","/qwen/stop"].includes(req.url) && req.method === "POST") {
      if (process.argv.includes("--attach")) return json(res,409,{error:"请通过 Jan 快捷方式打开应用。"});
      if(omni.busy())throw Error("请先结束绘图。");
      requestModel(req.url.slice("/qwen/".length));
      return json(res,202,await modelStatus());
    }
    if (req.url === "/start" && req.method === "POST" && req.headers["content-type"] === "application/pdf") {
      if ([...jobs.values()].some(job=>job.child && job.child.exitCode == null && !job.done)) {
        return json(res,429,{error:"本机正在处理另一个 PDF，请稍候。"});
      }
      const bytes = await body(req);
      if (!bytes.subarray(0,1024).includes(Buffer.from("%PDF-"))) return json(res,422,{error:"无法识别 PDF 文件。"});
      const mode = pdfMode();
      const digest = crypto.createHash("sha256").update(mode).update(bytes).digest("hex");
      const id = crypto.randomUUID();
      const dir = path.join(scratch,id);
      await fsp.mkdir(dir,{recursive:true});
      await fsp.writeFile(path.join(dir,"input.pdf"),bytes);
      const job = {directory:dir,message:"正在逐页检查。",done:false};
      jobs.set(id,job);
      job.child = spawn(python,[worker,dir,mode],{
        windowsHide:true, stdio:["ignore","pipe","ignore"],
        env:{...process.env,PYTHONDONTWRITEBYTECODE:"1",PYTHONUTF8:"1"},
      });
      job.child.on("error",()=>{job.error="无法启动本机 PDF 工作进程。";});
      const deadline = setTimeout(()=>{
        if (!job.done) {job.error="本机 PDF 处理超时。";job.child.kill();}
      },150000);
      deadline.unref();
      const lines = readline.createInterface({input:job.child.stdout});
      lines.on("line",line=>{
        try {Object.assign(job,JSON.parse(line));} catch {}
      });
      job.child.on("exit",()=>{
        clearTimeout(deadline);
        if (!job.done && !job.error) job.error="本机 PDF 处理提前结束。";
      });
      return json(res,202,{id,digest});
    }
    if (req.method === "POST" && req.url.startsWith("/import?") && req.headers["content-type"] === "application/octet-stream") {
      const name = new URL(req.url,"http://127.0.0.1").searchParams.get("name") ?? "";
      if (!name || name.length > 200 || /[<>:"/\\|?*\x00-\x1f]/.test(name) || /[. ]$/.test(name)
          || !documentTypes.includes(name.toLowerCase().split(".").pop())
          || /^(con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\.|$)/i.test(name)) {
        return json(res,415,{error:"此文件格式无法作为 Jan 文档附件。"});
      }
      const data = await body(req,200 * 1024 ** 2);
      if (!data.length) return json(res,422,{error:"文件为空。"});
      const digest = crypto.createHash("sha256").update(data).digest("hex");
      const dir = path.join(imports,digest);
      const file = path.join(dir,name);
      await fsp.mkdir(dir,{recursive:true});
      const stage = path.join(dir,crypto.randomUUID() + ".tmp");
      await fsp.writeFile(stage,data,{flag:"wx"});
      try {
        await fsp.rename(stage,file);
      } catch(error) {
        await fsp.unlink(stage).catch(()=>{});
        if (!fs.existsSync(file)) throw error;
      }
      return json(res,201,{path:file});
    }
    const match = /^\/(status|release)\/([a-f0-9-]{36})$/.exec(req.url);
    if (!match || !jobs.has(match[2])) return json(res,404,{error:"PDF 处理任务不存在。"});
    const [,action,id]=match;
    const job = jobs.get(id);
    if (action==="release" && req.method==="POST") {
      await cleanJob(id);
      return json(res,200,{released:true});
    }
    if (action==="status" && req.method==="GET") {
      const {message,done,pages,total,omitted,error}=job;
      return json(res,error?422:200,{message,done,pages,total,omitted,error});
    }
    return json(res,405,{error:"请求方式不支持。"});
  } catch (error) {
    return json(res,422,{error:error.message || "本机 PDF 接口错误。"});
  }
});

const attachments = "DropdownModelProvider-BLNp8Lyp.js";
const parsers = new Map([
  ["index-1h5KubUb.js","return await Z(\"plugin:rag|parse_document\",{filePath:e,fileType:t})"],
  ["index-zXFsfB81.js","return await ce(\"plugin:rag|parse_document\",{filePath:e,fileType:n})"],
]);
const budget = "let r=sa((c=(a=(i=e.settings)==null?void 0:i.ctx_len)==null?void 0:a.controller_props)==null?void 0:c.value);if(!r)try";
function replaceOne(text, needle, replacement) {
  if (text.split(needle).length !== 2) throw new Error("Jan PDF integration: unexpected application asset.");
  return text.replace(needle, replacement);
}

async function connect() {
  if (!app && !process.argv.includes("--attach")) {
    app = spawn(path.join(jan,"App/Jan-Desktop.exe"),[],{
      windowsHide:true,detached:true,stdio:"ignore",cwd:jan,
      env:{...process.env,JAN_DATA_ROOT:path.join(jan,"State"),JAN_DATA_FOLDER:path.join(jan,"Data"),WEBVIEW2_USER_DATA_FOLDER:path.join(jan,"WebView"),
           WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS:`--remote-debugging-port=${port}`},
    });
    app.once("error",error=>void finish(error));
    app.once("exit",()=>void finish());
    fs.writeFileSync(path.join(__dirname,"jan.pid"),String(app.pid));
    app.unref();
  }
  for(let tries=0;tries<50;tries++){
    try {
      browser=await chromium.connectOverCDP(`http://127.0.0.1:${port}`,{timeout:1500});
      return browser;
    } catch {await new Promise(resolve=>setTimeout(resolve,300));}
  }
  throw new Error("Jan WebView connection unavailable.");
}
function claimInstance() {
  const file = path.join(__dirname, "active.pid");
  try {
    const previous = Number(fs.readFileSync(file, "utf8"));
    if (previous > 0) {
      process.kill(previous, 0);
      try { showJan(Number(fs.readFileSync(path.join(__dirname,"jan.pid"),"utf8"))); } catch {}
      return false;
    }
  } catch {}
  try {fs.unlinkSync(file);} catch {}
  fs.writeFileSync(file, String(process.pid), {flag:"wx"});
  process.on("exit",()=>{
    for (const filename of ["jan.pid","active.pid"]) {
      try { fs.unlinkSync(path.join(__dirname,filename)); } catch {}
    }
  });
  return true;
}

function finish(error) {
  if (shutdown) return shutdown;
  shutdown = (async()=>{
    if (error) report(error);
    omni.close();
    server.close();
    server.closeAllConnections();
    await Promise.allSettled([
      ...[...jobs.keys()].map(cleanJob),
      ...(app?.pid ? [closeSession()] : []),
    ]);
    report("Jan session ended.");
    process.exit(error ? 1 : 0);
  })();
  return shutdown;
}

async function main() {
  if (!claimInstance()) return;
  const build = await checkUiBuild();
  uiCompatible = build.compatible;
  if (!uiCompatible) {
    report("Jan UI adapter disabled. Build verification differs: " +
      build.checked.filter(item=>!item.match).map(item=>path.basename(item.file)).join(", "));
  }
  await new Promise(resolve=>server.listen(0,"127.0.0.1",resolve));
  const endpoint=`http://127.0.0.1:${server.address().port}`;
  await bindWebView(endpoint);
}

async function bindWebView(endpoint, retry=true) {
  const b=await connect();
  const ctx=b.contexts()[0];
  if(!ctx) throw new Error("Jan WebView context unavailable.");
  await ctx.addInitScript(() => {
    if (location.origin !== "http://tauri.localhost" || localStorage.getItem("qwen-package-profile-v1")) return;
    localStorage.setItem("default-assistant-id", "qwen-loop");
    localStorage.setItem("qwen-package-profile-v1", "1");
  });
  const page=ctx.pages().find(x=>x.url().startsWith(origin)) || ctx.pages()[0] ||
    await ctx.waitForEvent("page",{timeout:60000});
  await page.waitForURL(url=>url.origin===origin,{timeout:60000});
  let threadSource;
  if(uiCompatible){
    try{threadSource=await loadThread(page,replaceOne);}
    catch(error){uiCompatible=false;report("Jan UI adapter disabled. "+error.message);}
  }
  if (uiCompatible) await ctx.route(url=>url.origin===origin && (url.pathname==="/assets/"+thread || providerAssets.has(path.posix.basename(url.pathname)) || parsers.has(path.posix.basename(url.pathname))),async route=>{
    const filename=path.posix.basename(new URL(route.request().url()).pathname);
    try {
      let source=filename===thread?threadSource:await fsp.readFile(path.join(__dirname,"assets",filename),"utf8");
      if (providerAssets.has(filename)) source=patchProvider(source,filename,replaceOne);
      if (filename!==attachments && !parsers.has(filename)) {
        await route.fulfill({body:source,contentType:"text/javascript; charset=utf-8"});
        return;
      }
      if(filename===attachments) {
        source=replaceOne(source,budget,budget.replace(";if(!r)try", "||sa(e.settings?.max_context_tokens?.controller_props?.value);if(!r)try"));
        source=replaceOne(source,"wd=async()=>{var g;try{if(!gd)", "wd=async(givenPaths)=>{var g;try{if(!gd)");
        source=replaceOne(source,'const P=await j.dialog().open({multiple:!0,filters:[{name:"Documents & Code"',
          'const P=Array.isArray(givenPaths)?givenPaths:await j.dialog().open({multiple:!0,filters:[{name:"Documents & Code"');
        source=replaceOne(source,"Mt=nt||ds||fr,Pd=", "Mt=nt||ds||fr||gd,Pd=");
        source=replaceOne(source,'Dd=g=>{if(g.preventDefault(),g.stopPropagation(),$e(!1),!Mt)', 'Dd=async g=>{if(g.preventDefault(),g.stopPropagation(),$e(!1),!Mt)');
        source=replaceOne(source,'H=P.filter(V=>!K.includes(V)&&!N.includes(V));if(H.length>0&&nt){const V=new DataTransfer;H.forEach(B=>V.items.add(B));const G={target:{files:V.files}};hs(G)}K.length>0&&kn(K),N.length>0&&ms(N)',
          'H=P.filter(V=>!K.includes(V)&&!N.includes(V));const docs=[],images=[],unsupported=[];for(const file of H){const ext=file.name.toLowerCase().split(".").pop();if(["jpg","jpeg","png"].includes(ext)&&nt)images.push(file);else if(gd&&window.__janCanDropDocument(file))docs.push(file);else unsupported.push(file.name)}if(images.length){const data=new DataTransfer;images.forEach(file=>data.items.add(file));hs({target:{files:data.files}})}if(K.length)kn(K);if(N.length)ms(N);if(unsupported.length)De.error("以下文件无法作为附件添加",{description:unsupported.join("、")});if(docs.length){const paths=[];for(const file of docs){if(cs>0&&file.size>cs*1024*1024){De.error("文件超过附件大小限制",{description:file.name});continue}try{paths.push(await window.__janDropDocument(file))}catch(err){De.error("无法添加文档",{description:file.name+" · "+err.message})}}if(paths.length)await wd(paths)}');
      } else {
        const original=parsers.get(filename);
        const type=filename==="index-1h5KubUb.js"?"t":"n";
        source=replaceOne(source,original,`return await window.__janPdfParse(e,${type},(p,m)=>${original.startsWith("return await Z")?"Z":"ce"}("plugin:rag|parse_document",{filePath:p,fileType:m}))`);
      }
      const renderer=(await fsp.readFile(path.join(__dirname,"renderer.js"),"utf8"))
        .replace("__JAN_PDF_ENDPOINT__",endpoint).replace("__JAN_PDF_KEY__",key)
        .replace("__USE_PDF_BRIDGE__", String(installOptions.pdf))
          .replace('"__JAN_DOCUMENT_TYPES__"', JSON.stringify(documentTypes));
      source=renderer.replace("/*OMNI_UI*/",()=>omniUi)+"\n"+source;
      await route.fulfill({body:source,contentType:"text/javascript; charset=utf-8"});
    } catch(error) {
      console.error(error.message);
      await route.abort().catch(()=>{});
    }
  });
  // A live CDP connection can miss WebView interception during cold start.
  // Verify the actual module before reloading, while the user has no chat to replay.
  if (uiCompatible) {
    const patched=await page.evaluate(async name=>{
      const r=await fetch("/assets/"+name,{cache:"no-store"});
      return r.ok && (await r.text()).includes("window.__janPdfParse");
    },attachments);
    if (!patched) {
      if (!retry) throw Error("Jan WebView did not receive the checked UI adapter.");
      report("Jan UI adapter missing before reload. Reconnecting to the same WebView.");
      await b.close(); // Disconnect Playwright from the externally owned Jan process.
      return bindWebView(endpoint,false);
    }
  }
  await page.reload({waitUntil:"domcontentloaded"});
  if (uiCompatible) {
    await page.waitForFunction(()=>typeof window.__janPdfParse==="function",undefined,{timeout:20000});
    report("Jan PDF processing active.");
    if (app?.pid) requestModel("start");
  }
  if (process.argv.includes("--attach")) b.once("disconnected",()=>void finish());
}
main().catch(error=>{
  if (app?.pid && app.exitCode == null) {
    report(error);
  } else {
    void finish(error);
  }
});
